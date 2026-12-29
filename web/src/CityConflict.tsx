import {useId} from 'react';
import coast from '../../sources/field/dec_mexico/map/coast.json';
import {fmt} from './data';

export const misplaced=coast.ids[0];

// The point by the coast is an existing restaurant with the same address.
// Nothing on this map assigns ID 7027 to that restaurant.
export function CityConflict(){
  const id=useId();
  const [[x,y],[u,v]]=coast.pins;
  const span=fmt(coast.km,2)+' 公里';
  const d='M'+x+' '+y+' L'+u+' '+v;
  return <figure className="rv-map rv-footprint door-map">
    <svg viewBox="0 0 352 232" role="img" aria-label={'7027 旧点在瓜达拉哈拉都会区，距同址的阿卡普尔科 KAP 店约 '+span+'。北朝上。'}>
      <defs>
        <pattern id={id+'ocean'} width="15" height="15" patternUnits="userSpaceOnUse">
          <path d="M1 8q3-3 6 0t6 0" stroke="#50899a" strokeWidth=".8" opacity=".2" fill="none"/>
        </pattern>
        <pattern id={id+'paper'} width="13" height="13" patternUnits="userSpaceOnUse">
          <circle cx="4" cy="4" r=".75" fill="#615d55" opacity=".18"/>
        </pattern>
      </defs>
      <rect width="352" height="232" fill="#b1d9e3"/>
      <rect width="352" height="232" fill={'url(#'+id+'ocean)'}/>
      <g transform="scale(.5)" strokeLinejoin="round">
        <path d={coast.land} fill="#f0ebe3" stroke="#fdfbf8" strokeWidth="7"/>
        <path d={coast.land} fill={'url(#'+id+'paper)'}/>
        <path d={coast.states} fill="none" stroke="#aaa294" strokeWidth="1.9"/>
      </g>
      <g stroke="#fff" strokeWidth="4" paintOrder="stroke" fill="#161616" fontSize="13" fontWeight="720">
        <text x="14" y="23">N</text>
        <path d="M19 28L12 47 19 43 26 47Z" strokeLinejoin="round"/>
      </g>
      <path d={d} stroke="#fff" strokeWidth="5"/>
      <path d={d} stroke="#222" strokeWidth="2" strokeDasharray="5 4"/>
      <g transform={'translate('+x+' '+y+')'}>
        <circle r="10" fill="#1e1f20" stroke="white" strokeWidth="2"/>
        <path d="M-3.5 -3.5L3.5 3.5M-3.5 3.5L3.5 -3.5" stroke="#fff" strokeWidth="2.5" strokeLinecap="round"/>
        <path d="M10 0H24" stroke="#1e1f20" strokeWidth="2"/>
        <rect x="22" y="-15" rx="7" width="165" height="30" fill="#202123" stroke="white" strokeWidth="1.5"/>
        <text x="104" y="5" textAnchor="middle" fontSize="14" fontWeight="690" fill="white">瓜达拉哈拉 · 旧点</text>
      </g>
      <g transform={'translate('+u+' '+v+')'}>
        <circle r="13" fill="#fff" opacity=".85"/>
        <circle r="8" fill="#ffbc0d" stroke="#171717" strokeWidth="2"/>
        <circle r="3.2" fill="#181818"/>
        <path d="M5 -6L20 -26" stroke="white" strokeWidth="5"/>
        <path d="M5 -6L20 -26" stroke="#171717" strokeWidth="2"/>
        <rect x="2" y="-51" width="127" height="29" rx="7" fill="#ffbc0d" stroke="#27211a" strokeWidth="1.4"/>
        <text x="65" y="-31" fill="#131313" fontSize="15" fontWeight="730" textAnchor="middle">阿卡普尔科</text>
      </g>
      <g fontSize="13" fontWeight="600" fill="#151515" stroke="white" strokeWidth="4" strokeLinejoin="round" paintOrder="stroke">
        <text x="64" y="164" fill="#346676" stroke="#c4e5ee" letterSpacing="4" textAnchor="middle">太平洋</text>
        <text x="260" y="27" textAnchor="middle" fill="#62594c" letterSpacing="4">墨西哥</text>
        <path d={'M16 209v6h'+coast.bar+'v-6'} stroke="white" strokeWidth="5" fill="none"/>
        <path d={'M16 209v6h'+coast.bar+'v-6'} stroke="#161616" strokeWidth="2" fill="none"/>
        <text x={22+coast.bar} y="219">200 km</text>
        <text x="337" y="219" textAnchor="end" fontWeight="745" fontSize="15">{span}</text>
      </g>
    </svg>
    <figcaption><span>旧点与同址 KAP 店</span>
      <a href="https://www.naturalearthdata.com/" target="_blank" rel="noreferrer">Natural Earth</a>
    </figcaption>
  </figure>;
}
