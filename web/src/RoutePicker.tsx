// Adapted from coss/ui toggle-group (MIT, see web/licenses/coss.txt).
import { Toggle } from '@base-ui/react/toggle';
import { ToggleGroup } from '@base-ui/react/toggle-group';
import { type Route, names, fmt } from './data';
import burger from './burger.webp';
import bucket from './bucket.webp';

export const routeOrder:Route[] = ['both','mcd','kfc'];

export function RouteSymbol({brand}:{brand:Route}){
  return <span className={'route-symbol symbol-'+brand} aria-hidden="true">
    {brand!=='kfc'&&<i className="dot-mcd"/>}
    {brand!=='mcd'&&<i className="dot-kfc"/>}
  </span>;
}

type PickerProps={
  which:Route;
  onChoose:(route:Route)=>void;
  label?:string;
  className?:string;
  food?:boolean;
  kilometres?:(route:Route)=>number;
};

export function RoutePicker({which,onChoose,label='选择品牌',className='',food,kilometres}:PickerProps){
  return <ToggleGroup<Route> className={'route-picker '+className}
    data-slot="toggle-group" orientation="horizontal" aria-label={label}
    value={[which]} onValueChange={values=>{
      // This is a required single choice. A second click on the active brand
      // must leave a custom departure, an open chapter or the playhead intact.
      const next=values[0];
      if(next && next!==which)onChoose(next);
    }}>
    {routeOrder.map(brand=><Toggle key={brand} value={brand} data-brand={brand} data-slot="toggle"
      aria-label={names[brand]} aria-description={kilometres?fmt(kilometres(brand))+' 公里':undefined}>
      {food?<span className="snack" aria-hidden="true">
        {brand!=='kfc'&&<img src={burger} alt=""/>}
        {brand!=='mcd'&&<img src={bucket} alt=""/>}
      </span>:<RouteSymbol brand={brand}/>}
      {kilometres?<span className="route-total">{names[brand]}
        <small>{fmt(kilometres(brand))}<span> km</span></small>
      </span>:names[brand]}
    </Toggle>)}
  </ToggleGroup>;
}
