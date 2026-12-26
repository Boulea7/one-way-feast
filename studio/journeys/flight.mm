// Small headless Metal surface. One device, library and upload per route.
#import <Metal/Metal.h>
#import <Foundation/Foundation.h>
#include <cstdio>
#include <cstring>

static id<MTLDevice> device;
static id<MTLCommandQueue> queue;
static id<MTLRenderPipelineState> ground, lines, sparks;
static id<MTLTexture> screen, relief;
static id<MTLBuffer> path, shops;
static NSUInteger segments, stops;

static id<MTLRenderPipelineState> build(id<MTLLibrary> library, NSString *vs, NSString *fs, bool alpha) {
    auto info = [MTLRenderPipelineDescriptor new];
    info.vertexFunction = [library newFunctionWithName:vs];
    info.fragmentFunction = [library newFunctionWithName:fs];
    auto attachment = info.colorAttachments[0];
    attachment.pixelFormat = MTLPixelFormatRGBA8Unorm;
    if (alpha) {
        attachment.blendingEnabled = YES;
        attachment.sourceRGBBlendFactor = MTLBlendFactorOne;
        attachment.destinationRGBBlendFactor = MTLBlendFactorOneMinusSourceAlpha;
        attachment.sourceAlphaBlendFactor = MTLBlendFactorZero;
        attachment.destinationAlphaBlendFactor = MTLBlendFactorOne;
    }
    NSError *error = nil;
    auto result = [device newRenderPipelineStateWithDescriptor:info error:&error];
    if (!result) fprintf(stderr,"%s\n",error.localizedDescription.UTF8String);
    return result;
}

static id<MTLTexture> texture(unsigned w, unsigned h, bool screen, bool mip) {
    auto desc=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm
                       width:w height:h mipmapped:mip];
    desc.storageMode = MTLStorageModeShared;
    desc.usage = screen ? MTLTextureUsageRenderTarget : MTLTextureUsageShaderRead;
    return [device newTextureWithDescriptor:desc];
}

extern "C" int prepare(const char *source, unsigned width, unsigned height,
                       const void *pixels, unsigned w, unsigned h, const void *vertices,
                       unsigned count, const void *nodes, unsigned size) {
    @autoreleasepool {
        device = MTLCreateSystemDefaultDevice();
        if (!device || !device.hasUnifiedMemory || count < 2 || size < 2) return 1;
        queue = [device newCommandQueue];
        NSError *error = nil;
        auto library = [device newLibraryWithSource:[NSString stringWithUTF8String:source]
                                           options:nil error:&error];
        if (!library) {
            fprintf(stderr,"%s\n",error.localizedDescription.UTF8String);
            return 2;
        }
        ground=build(library,@"coverSky",@"shade",false);
        lines=build(library,@"strand",@"threadLight",true);
        sparks=build(library,@"star",@"pinLight",true);
        if (!ground || !lines || !sparks) return 3;
        screen=texture(width,height,true,false);
        relief=texture(w,h,false,true);
        path=[device newBufferWithBytes:vertices length:count*16 options:MTLResourceStorageModeShared];
        shops=[device newBufferWithBytes:nodes length:size*16 options:MTLResourceStorageModeShared];
        if (!screen || !relief || !path || !shops) return 4;
        [relief replaceRegion:MTLRegionMake2D(0,0,w,h) mipmapLevel:0 withBytes:pixels bytesPerRow:w*4];
        auto cmd=[queue commandBuffer];
        auto blit=[cmd blitCommandEncoder];
        [blit generateMipmapsForTexture:relief];
        [blit endEncoding];
        [cmd commit]; [cmd waitUntilCompleted];
        segments=count-1; stops=size;
        return cmd.status==MTLCommandBufferStatusCompleted ? 0 : 5;
    }
}

extern "C" int draw(const float *parameters, unsigned visible, void *image) {
    @autoreleasepool {
        auto cmd=[queue commandBuffer];
        auto pass=[MTLRenderPassDescriptor renderPassDescriptor];
        pass.colorAttachments[0].texture = screen;
        pass.colorAttachments[0].loadAction = MTLLoadActionDontCare;
        pass.colorAttachments[0].storeAction = MTLStoreActionStore;
        auto encoder = [cmd renderCommandEncoderWithDescriptor:pass];
        [encoder setFragmentTexture:relief atIndex:0];
        [encoder setRenderPipelineState:ground];
        [encoder setFragmentBytes:parameters length:96 atIndex:0];
        [encoder setVertexBytes:parameters length:96 atIndex:0];
        [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:3];
        [encoder setRenderPipelineState:lines];
        [encoder setVertexBuffer:path offset:0 atIndex:1];
        if(visible>0) [encoder drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0
                               vertexCount:6 instanceCount:MIN((NSUInteger)visible,segments)];
        [encoder setVertexBuffer:shops offset:0 atIndex:1];
        [encoder setRenderPipelineState:sparks];
        [encoder drawPrimitives:MTLPrimitiveTypePoint vertexStart:0 vertexCount:stops];
        [encoder endEncoding];
        [cmd commit]; [cmd waitUntilCompleted];
        if (cmd.status!=MTLCommandBufferStatusCompleted) {
            fprintf(stderr,"%s\n",cmd.error.localizedDescription.UTF8String);
            return 1;
        }
        [screen getBytes:image bytesPerRow:screen.width*4
                 fromRegion:MTLRegionMake2D(0,0,screen.width,screen.height) mipmapLevel:0];
        return 0;
    }
}
