import directory from '../../sources/field/dec_mu/atlas.json';

export type SiteMapData={
  shapes:string[];
  labels:string[];
  marker:[number,number];
  mode:'pair'|'shift'|'inside';
};
export const siteMaps=new Map<string,SiteMapData>(Object.entries(directory.maps) as [string,SiteMapData][]);
export const siteShapes=new Map<string,number[][]>(Object.entries(directory.shapes));

// A named restaurant marker is a better reference than the nearest entry
// in the general city gazetteer. Source addresses and coordinates stay intact.
export const branchRefs=new Map<string,{label:string;metres:number}>(Object.entries(directory.matches));
const goodlands='毛里求斯肯德基目录只列出一家 Goodlands 餐厅。两个旧点都可能与它有关，未计入第三站，两处是否均在营业仍待核实。';
export const branchWarnings=new Map([
  ['k-5e4b044c7cb19',goodlands],['k-0cf4fc1ec51b5',goodlands],
  ['m-4f7fe58172703','此点靠近 Highlands 加油站，品牌目录没有相符的麦当劳标记。还不能确认它是否仍在营业。']
]);
