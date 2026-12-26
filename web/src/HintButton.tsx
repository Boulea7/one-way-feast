// coss/ui tooltip (MIT, web/licenses/coss.txt). The trigger remains a native button.
import { Tooltip } from '@base-ui/react/tooltip';
import { type ButtonHTMLAttributes, type ReactNode } from 'react';

type Props=ButtonHTMLAttributes<HTMLButtonElement>&{
  hint:ReactNode;
  side?:'top'|'bottom'|'left'|'right';
};

export function HintButton({hint,side='top',children,...props}:Props){
  return <Tooltip.Root>
    <Tooltip.Trigger render={<button type="button" {...props}/>} delay={340} data-slot="tooltip-trigger">
      {children}
    </Tooltip.Trigger>
    <Tooltip.Portal>
      <Tooltip.Positioner data-slot="tooltip-positioner" align="center" side={side} sideOffset={8} className="hint-anchor">
        <Tooltip.Popup className="hint-bubble" data-slot="tooltip-popup">
          <Tooltip.Viewport data-slot="tooltip-viewport">{hint}</Tooltip.Viewport>
        </Tooltip.Popup>
      </Tooltip.Positioner>
    </Tooltip.Portal>
  </Tooltip.Root>;
}
