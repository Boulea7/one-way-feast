// Static coss/ui Table slots and Spinner, available before the map data arrives.
// The offline build reads the same published distances as the interactive atlas.
import {createElement} from 'react';
import {renderToStaticMarkup} from 'react-dom/server';
import {LoaderCircle} from 'lucide-react';

const number=n=>Math.round(n).toLocaleString('en-US');
const labels={both:'两家一起',mcd:'只吃麦当劳',kfc:'只吃肯德基'};

export function openingPage(html,stats){
  function row(k){
    const route=stats.routes[k];
    const symbol=k==='both'?'gold red':k==='kfc'?'red':'gold';
    return `<tr data-slot="table-row" data-route="${k}">
      <th data-slot="table-head" scope="row"><i class="${symbol}" aria-hidden="true"></i>${labels[k]}</th>
      <td data-slot="table-cell">${number(route.stops)}</td>
      <td data-slot="table-cell">${number(route.distance_km)}</td>
    </tr>`;
  }
  const spin=renderToStaticMarkup(createElement(LoaderCircle,{size:16,'aria-hidden':'true'}));
  return html.replace('<!--ROUTES-->',Object.keys(labels).map(row).join('\n'))
    .replace('<!--SPINNER-->',spin)
    .replaceAll('{{STOPS}}',number(stats.routes.both.stops));
}
