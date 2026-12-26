// coss/ui Menu, condensed to the parts needed by this atlas (MIT, web/licenses/coss.txt).
import { Menu } from '@base-ui/react/menu';
import type { ReactNode } from 'react';
import { Check, ChevronDown, Menu as Bars } from 'lucide-react';

type Action={label:string;icon:ReactNode;selected?:boolean} & (
  {click:()=>void;href?:never} | {href:string;click?:never}
);
type NavProps={label:string;items:Action[];button?:ReactNode;className:string};

export function NavMenu({label,items,button,className}:NavProps){
  return <Menu.Root modal={false}>
    <Menu.Trigger className={className} aria-label={label} data-slot="menu-trigger">
      {button??<Bars/>}{button&&<ChevronDown className="dropdown-indicator"/>}
    </Menu.Trigger>
    <Menu.Portal>
      <Menu.Positioner align="end" sideOffset={8} className="nav-popover" data-slot="menu-positioner">
        <Menu.Popup className="nav-choices" data-slot="menu-popup" aria-label={label}>
          {items.map(item=>{
            const body=<>{item.icon}<span>{item.label}</span></>;
            return item.href?
              <Menu.LinkItem key={item.label} href={item.href} rel="noreferrer" target="_blank">{body}</Menu.LinkItem>:
              <Menu.Item key={item.label} onClick={item.click} data-selected={item.selected||undefined}
                aria-label={item.selected?item.label+'，当前速度':undefined}>
                {body}{item.selected&&<Check className="speed-check" aria-hidden="true"/>}
              </Menu.Item>;
          })}
        </Menu.Popup>
      </Menu.Positioner>
    </Menu.Portal>
  </Menu.Root>
}
