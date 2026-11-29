/*! @alacris/ui v0.14.1 | MIT */
import{a as Jr,b as Qr,c as Zr,d as ea,e as ta,f as oa,g as na,h as ia,i as ra}from"./chunk-OWNBGV4P.js";import{a as xn,b as sa,c as la,d as ie,e as ko,f as pt,g as O,h as ee,i as ca,j as G,k as da,l as Ge,m as At}from"./chunk-YMUDL3EY.js";import{a as e,b as aa}from"./chunk-LKR5X5JC.js";import{i as _r,j as Ur,k as Kr,l as Xr,n as Yr,o as Gr}from"./chunk-KEUGS2PS.js";import"./chunk-KCKN63VL.js";function je(t){try{return getComputedStyle(t).direction==="rtl"}catch{return!1}}function No(t,o){return o==="end"!==je(t)?"right":"left"}var $t=t=>`
  ${t} {
    position: fixed;
    inset: 0;
    inline-size: auto;
    block-size: auto;
    max-inline-size: none;
    max-block-size: none;
    margin: 0;
    padding: 0;
    border: none;
    background: transparent;
    overflow: visible;
  }
  ${t}::backdrop { display: none; }
`,Wo=(t="0px")=>`
  padding-top: calc(var(--ui-vv-top, 0px) + max(${t}, env(safe-area-inset-top, 0px)));
  padding-bottom: calc(var(--ui-vv-bottom, 0px) + max(${t}, env(safe-area-inset-bottom, 0px)));
  padding-left: max(${t}, env(safe-area-inset-left, 0px));
  padding-right: max(${t}, env(safe-area-inset-right, 0px));
`;function jo(){let t=typeof window<"u"?window.visualViewport:null;if(!t||Math.abs((t.scale||1)-1)>.01)return{top:0,bottom:0};let o=wi(),n=Math.max(0,Math.round(t.offsetTop)),i=Math.max(0,Math.round(o-t.height-t.offsetTop));return{top:n,bottom:i}}function wi(){let t=document.documentElement;return document.compatMode==="CSS1Compat"&&t?.clientHeight?t.clientHeight:window.innerHeight}function kn(){let{top:t,bottom:o}=jo();return{top:t,bottom:wi()-o}}function pa(t,{top:o,bottom:n}=jo()){t?.style&&(t.toggleAttribute?.("data-keyboard",n>0),o?t.style.setProperty("--ui-vv-top",`${o}px`):t.style.removeProperty("--ui-vv-top"),n?t.style.setProperty("--ui-vv-bottom",`${n}px`):t.style.removeProperty("--ui-vv-bottom"))}function zi(t){let o=typeof window<"u"?window.visualViewport:null,n="",i=()=>{let a=jo(),r=`${a.top},${a.bottom}`;r!==n&&(n=r,t(a))};return i(),o?(o.addEventListener("resize",i),o.addEventListener("scroll",i),window.addEventListener("resize",i),()=>{o.removeEventListener("resize",i),o.removeEventListener("scroll",i),window.removeEventListener("resize",i)}):()=>{}}function Ze(t,o){let n=0;return zi(i=>{pa(t,i);let a=i.bottom>n;if(n=i.bottom,!a||!o)return;let r=()=>{let s=ua();s&&fa(o,s)&&s.scrollIntoView?.({block:"nearest",inline:"nearest"})};typeof requestAnimationFrame=="function"?requestAnimationFrame(r):r()})}function ua(){let t=document.activeElement;for(;t?.shadowRoot?.activeElement;)t=t.shadowRoot.activeElement;return t}function fa(t,o){for(let n=o;n;n=n.getRootNode?.()?.host)if(t.contains(n))return!0;return!1}var ma={top:"top",bottom:"top",left:"left",right:"left"},wn={top:"bottom",bottom:"top",left:"right",right:"left"},Si={top:"bottom",bottom:"top",left:"right",right:"left"};function Mi(t,o,n={}){let{placement:i="bottom-start",offset:a=4,flip:r=!0,matchWidth:s=!1,minWidth:l=0,keepSide:d=null,padding:c=8}=n,p=je(o),m=o.getBoundingClientRect(),{top:g,bottom:f}=kn(),u=window.innerWidth,C=u>0?Math.max(0,u-c*2):1/0;if(s||l>0){let q=Math.max(s?m.width:0,l);t.style.minInlineSize=`${Math.min(q,C)}px`}t.style.maxHeight="",t.style.maxWidth="",t.style.left="0px",t.style.right="auto";let[h,D="start"]=i.split("-"),B=()=>h==="top"||h==="bottom",L=()=>({w:t.offsetWidth,h:t.offsetHeight}),{w:V,h:$}=L(),A={bottom:f-m.bottom-a-c,top:m.top-g-a-c,right:u-m.right-a-c,left:m.left-a-c},v=()=>B()?$:V;d&&(d===h||d===wn[h])&&A[d]>=v()?h=d:r&&A[h]<v()&&A[wn[h]]>A[h]&&(h=wn[h]),B()?t.style.maxHeight=`${Math.max(0,A[h])}px`:t.style.maxWidth=`${Math.max(0,A[h])}px`,{w:V,h:$}=L();let S,y,P;if(B()){y=h==="bottom"?m.bottom+a:m.top-a-$;let q=D==="start"?!p:D==="end"?p:null;S=q===null?m.left+m.width/2-V/2:q?m.left:m.right-V,P=q===null?"center":q?"left":"right"}else S=h==="right"?m.right+a:m.left-a-V,y=D==="start"?m.top:D==="end"?m.bottom-$:m.top+m.height/2-$/2,P=D==="start"?"top":D==="end"?"bottom":"center";return B()?S=Math.max(c,Math.min(S,u-V-c)):y=Math.max(g+c,Math.min(y,f-$-c)),t.style.left=`${S}px`,t.style.top=`${y}px`,t.style.right="auto",t.style.bottom="auto",t.style.transformOrigin=B()?`${P} ${Si[h]}`:`${Si[h]} ${P}`,{placement:D?`${h}-${D}`:h,side:h,width:V,[ma[h]]:!0}}function Re(t,o,n={}){let{steadyWidth:i=!1,padding:a=8}=n,r=0,s=null,l=(g=!1)=>{if(!t.isConnected)return;let f=Mi(t,o,{...n,minWidth:i?r:n.minWidth||0,keepSide:g?s:null});if(s=f.side,i&&f.width>r){r=f.width;let u=window.innerWidth,C=u>0?Math.max(0,u-a*2):1/0;t.style.minInlineSize=`${Math.min(r,C)}px`}},d=()=>l(!1);d();let c=typeof requestAnimationFrame=="function"?requestAnimationFrame(d):0;window.addEventListener("scroll",d,{capture:!0,passive:!0}),window.addEventListener("resize",d,{passive:!0});let p=window.visualViewport;p?.addEventListener("resize",d,{passive:!0}),p?.addEventListener("scroll",d,{passive:!0});let m=typeof ResizeObserver=="function"?new ResizeObserver(g=>{let f=g.some(u=>u.target===o);l(!f)}):null;return m?.observe(o),m?.observe(t),()=>{c&&cancelAnimationFrame(c),window.removeEventListener("scroll",d,{capture:!0}),window.removeEventListener("resize",d),p?.removeEventListener("resize",d),p?.removeEventListener("scroll",d),m?.disconnect()}}var zn=["a[href]","button:not([disabled])","input:not([disabled]):not([type=hidden])","select:not([disabled])","textarea:not([disabled])",'[tabindex]:not([tabindex="-1"])',"audio[controls]","video[controls]",'[contenteditable]:not([contenteditable="false"])'].join(",");function Sn(t){let o=[];t.shadowRoot&&o.push(...t.shadowRoot.querySelectorAll(zn));for(let n of t.querySelectorAll("*"))if(n.matches?.(zn))o.push(n);else if(n.shadowRoot){let i=n.shadowRoot.querySelector(zn);i&&o.push(i)}return o.filter(n=>n.getClientRects===void 0||n.getClientRects().length>0||n.offsetParent!==null)}function ut(t,{initial:o,restore:n}={}){let i=n||document.activeElement;(o||Sn(t)[0]||t).focus?.();let r=s=>{if(s.key!=="Tab")return;let l=Sn(t);if(!l.length){s.preventDefault();return}let d=l[0],c=l[l.length-1],p=t.shadowRoot?.activeElement||document.activeElement;s.shiftKey&&(p===d||p===t)?(s.preventDefault(),c.focus()):!s.shiftKey&&p===c&&(s.preventDefault(),d.focus())};return t.addEventListener("keydown",r),()=>{t.removeEventListener("keydown",r),i?.focus?.()}}var Ci=0,wo=null;function et(){if(++Ci===1){let o=document.documentElement,n=window.innerWidth-o.clientWidth;wo={overflow:o.style.overflow,pad:o.style.paddingInlineEnd},o.style.overflow="hidden",n>0&&(o.style.paddingInlineEnd=`${n}px`)}let t=!1;return()=>{if(!t&&(t=!0,--Ci===0&&wo)){let o=document.documentElement;o.style.overflow=wo.overflow,o.style.paddingInlineEnd=wo.pad,wo=null}}}function Oe(t,o={}){let{selector:n="[role]",items:i,listenOn:a,orientation:r="horizontal",wrap:s=!0,skip:l,onMove:d}=o,c=()=>(i?[...i()]:[...t.querySelectorAll(n)]).filter(L=>!l?.(L)),p=(L,V)=>{for(let $ of L)$.tabIndex=$===V?0:-1},m=(L,V)=>{let $=V?.composedPath?.()||[],A=L.findIndex(y=>$.includes(y));if(A>=0)return A;let v=document.activeElement,S=L.indexOf(v);return S>=0?S:L.findIndex(y=>y.contains?.(v))},g=(L,V,$)=>{let A=c();if(!A.length)return;let v=V!==void 0?V:m(A,$);V===void 0&&(v<0?v=0:(v+=L,s?v=(v+A.length)%A.length:v=Math.max(0,Math.min(A.length-1,v))));let S=A[v];p(A,S),S.focus(),d?.(S,v)},f=r!=="vertical",u=r!=="horizontal",C=L=>{if(L.defaultPrevented)return;let V=c();if(!V.length)return;let $=L.composedPath();if(!V.some(v=>$.includes(v))&&!$.includes(t))return;let A=f&&je(t)?-1:1;switch(L.key){case"ArrowRight":f&&(L.preventDefault(),g(A,void 0,L));break;case"ArrowLeft":f&&(L.preventDefault(),g(-A,void 0,L));break;case"ArrowDown":u&&(L.preventDefault(),g(1,void 0,L));break;case"ArrowUp":u&&(L.preventDefault(),g(-1,void 0,L));break;case"Home":L.preventDefault(),g(0,0,L);break;case"End":L.preventDefault(),g(0,c().length-1,L);break}},h=()=>{let L=c();if(!L.length)return;let V=L.find($=>$.tabIndex===0)||L[0];p(L,V)},D=a||t;D.addEventListener("keydown",C),h();let B=L=>{let V=c(),$=typeof L=="number"?V[L]:L;return $?(p(V,$),$):null};return{focus(L){B(L)?.focus()},activate:B,refresh:h,destroy(){D.removeEventListener("keydown",C)}}}function Tt(t){let o=n=>{n.key==="Escape"&&(n.preventDefault(),n.stopPropagation(),t(n))};return window.addEventListener("keydown",o,!0),()=>window.removeEventListener("keydown",o,!0)}import{effect as Li,onCleanup as ga,untrack as ba}from"../core/alacris.js";function ze(t,{name:o,value:n,checked:i,disabled:a}){let r=()=>{let l=i?!!i():!0,d=n?n():"on";return l?d==null||d===""?i?"on":String(d??""):String(d):null};if(t.internals?.setFormValue){let l=ba(()=>({value:n?.(),checked:i?.()}));Li(()=>{t.internals.setFormValue(a&&a()?null:r())}),t.onFormReset||(t.onFormReset=()=>{n?.set(l.value),i?.set(l.checked)});return}let s=null;Li(()=>{let l=o?o():"",d=r();!!l&&!(a&&a())&&d!==null?(s||(s=document.createElement("input"),s.type="hidden",t.append(s)),s.name=l,s.value=d):s&&(s.remove(),s=null)}),ga(()=>{s?.remove(),s=null})}import{signal as ha}from"../core/alacris.js";var _o=new Map,Vi=new Set,zo=ha(0),Mn=t=>String(t).replace(/_/g,"-");function Ei(t){for(let o in t)_o.set(Mn(o),t[o]);zo.update(o=>o+1)}var So=t=>t?_o.get(Mn(t)):void 0,$a=()=>[..._o.keys()];function Ai(t){let o=Mn(t);!o||_o.has(o)||Vi.has(o)||(Vi.add(o),console.warn(`ui-icon: "${t}" is not registered. Names are kebab-case (arrow-forward); underscores are accepted. iconNames() lists the set; registerIcons() adds more.`))}Ei({add:"M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6v2z","arrow-back":"M20 11H7.83l5.59-5.59L12 4l-8 8 8 8 1.41-1.41L7.83 13H20v-2z","arrow-forward":"M12 4l-1.41 1.41L16.17 11H4v2h12.17l-5.58 5.59L12 20l8-8z","arrow-drop-down":"M7 10l5 5 5-5z","arrow-drop-up":"M7 14l5-5 5 5z","arrow-upward":"M4 12l1.41 1.41L11 7.83V20h2V7.83l5.58 5.59L20 12l-8-8-8 8z","arrow-downward":"M20 12l-1.41-1.41L13 16.17V4h-2v12.17l-5.58-5.59L4 12l8 8 8-8z",calendar:"M19 3h-1V1h-2v2H8V1H6v2H5c-1.11 0-1.99.9-1.99 2L3 19c0 1.1.89 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 16H5V8h14v11zM7 10h5v5H7z",cancel:"M12 2C6.47 2 2 6.47 2 12s4.47 10 10 10 10-4.47 10-10S17.53 2 12 2zm5 13.59L15.59 17 12 13.41 8.41 17 7 15.59 10.59 12 7 8.41 8.41 7 12 10.59 15.59 7 17 8.41 13.41 12 17 15.59z",check:"M8.95 19.1 3.65 13.8 6.45 11 8.95 13.5 17.55 4.9 20.35 7.7z","check-circle":"M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z","chevron-left":"M15.41 7.41L14 6l-6 6 6 6 1.41-1.41L10.83 12z","chevron-right":"M10 6L8.59 7.41 13.17 12l-4.58 4.59L10 18l6-6z",clock:"M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zM12 20c-4.42 0-8-3.58-8-8s3.58-8 8-8 8 3.58 8 8-3.58 8-8 8zm.5-13H11v6l5.25 3.15.75-1.23-4.5-2.67z",close:"M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z","dark-mode":"M12 3c-4.97 0-9 4.03-9 9s4.03 9 9 9 9-4.03 9-9c0-.46-.04-.92-.1-1.36-.98 1.37-2.58 2.26-4.4 2.26-2.98 0-5.4-2.42-5.4-5.4 0-1.81.89-3.42 2.26-4.4-.44-.06-.9-.1-1.36-.1z",delete:"M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z",download:"M5 20h14v-2H5v2zM19 9h-4V3H9v6H5l7 7 7-7z","filter-list":"M10 18h4v-2h-4v2zM3 6v2h18V6H3zm3 7h12v-2H6v2z",edit:"M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34a.9959.9959 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z",error:"M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z",favorite:"M12 21.35l-1.45-1.32C5.4 15.36 2 12.28 2 8.5 2 5.42 4.42 3 7.5 3c1.74 0 3.41.81 4.5 2.09C13.09 3.81 14.76 3 16.5 3 19.58 3 22 5.42 22 8.5c0 3.78-3.4 6.86-8.55 11.54L12 21.35z","first-page":"M18.41 16.59L13.82 12l4.59-4.59L17 6l-6 6 6 6zM6 6h2v12H6z",home:"M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z",keyboard:"M20 5H4c-1.1 0-1.99.9-1.99 2L2 17c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm-9 3h2v2h-2V8zm0 3h2v2h-2v-2zM8 8h2v2H8V8zm0 3h2v2H8v-2zm-1 2H5v-2h2v2zm0-3H5V8h2v2zm9 7H8v-2h8v2zm0-4h-2v-2h2v2zm0-3h-2V8h2v2zm3 3h-2v-2h2v2zm0-3h-2V8h2v2z",info:"M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z","last-page":"M5.59 7.41L10.18 12l-4.59 4.59L7 18l6-6-6-6zM16 6h2v12h-2z","light-mode":"M12 7c-2.76 0-5 2.24-5 5s2.24 5 5 5 5-2.24 5-5-2.24-5-5-5zM2 13h2c.55 0 1-.45 1-1s-.45-1-1-1H2c-.55 0-1 .45-1 1s.45 1 1 1zm18 0h2c.55 0 1-.45 1-1s-.45-1-1-1h-2c-.55 0-1 .45-1 1s.45 1 1 1zM11 2v2c0 .55.45 1 1 1s1-.45 1-1V2c0-.55-.45-1-1-1s-1 .45-1 1zm0 18v2c0 .55.45 1 1 1s1-.45 1-1v-2c0-.55-.45-1-1-1s-1 .45-1 1zM5.99 4.58a.996.996 0 0 0-1.41 0 .996.996 0 0 0 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0s.39-1.03 0-1.41L5.99 4.58zm12.37 12.37a.996.996 0 0 0-1.41 0 .996.996 0 0 0 0 1.41l1.06 1.06c.39.39 1.03.39 1.41 0a.996.996 0 0 0 0-1.41l-1.06-1.06zm1.06-10.96a.996.996 0 0 0 0-1.41.996.996 0 0 0-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06zM7.05 18.36a.996.996 0 0 0 0-1.41.996.996 0 0 0-1.41 0l-1.06 1.06c-.39.39-.39 1.03 0 1.41s1.03.39 1.41 0l1.06-1.06z",menu:"M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z","more-horiz":"M6 10c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm12 0c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm-6 0c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z","more-vert":"M12 8c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z",palette:"M12 3c-4.97 0-9 4.03-9 9s4.03 9 9 9c.83 0 1.5-.67 1.5-1.5 0-.39-.15-.74-.39-1.01-.23-.26-.38-.61-.38-.99 0-.83.67-1.5 1.5-1.5H16c2.76 0 5-2.24 5-5 0-4.42-4.03-8-9-8zm-5.5 9c-.83 0-1.5-.67-1.5-1.5S5.67 9 6.5 9 8 9.67 8 10.5 7.33 12 6.5 12zm3-4C8.67 8 8 7.33 8 6.5S8.67 5 9.5 5s1.5.67 1.5 1.5S10.33 8 9.5 8zm5 0c-.83 0-1.5-.67-1.5-1.5S13.67 5 14.5 5s1.5.67 1.5 1.5S15.33 8 14.5 8zm3 4c-.83 0-1.5-.67-1.5-1.5S16.67 9 17.5 9s1.5.67 1.5 1.5-.67 1.5-1.5 1.5z",person:"M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z",refresh:"M17.65 6.35C16.2 4.9 14.21 4 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08c-.82 2.33-3.04 4-5.65 4-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z",remove:"M19 13H5v-2h14v2z",search:"M15.5 14h-.79l-.28-.27C15.41 12.59 16 11.11 16 9.5 16 5.91 13.09 3 9.5 3S3 5.91 3 9.5 5.91 16 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z",send:"M2.01 21L23 12 2.01 3 2 10l15 2-15 2z",stop:"M6 6h12v12H6z",settings:"M19.14 12.94c.04-.3.06-.61.06-.94 0-.32-.02-.64-.07-.94l2.03-1.58c.18-.14.23-.41.12-.61l-1.92-3.32c-.12-.22-.37-.29-.59-.22l-2.39.96c-.5-.38-1.03-.7-1.62-.94l-.36-2.54c-.04-.24-.24-.41-.48-.41h-3.84c-.24 0-.43.17-.47.41l-.36 2.54c-.59.24-1.13.57-1.62.94l-2.39-.96c-.22-.08-.47 0-.59.22L2.74 8.87c-.12.21-.08.47.12.61l2.03 1.58c-.05.3-.09.63-.09.94s.02.64.07.94l-2.03 1.58c-.18.14-.23.41-.12.61l1.92 3.32c.12.22.37.29.59.22l2.39-.96c.5.38 1.03.7 1.62.94l.36 2.54c.05.24.24.41.48.41h3.84c.24 0 .44-.17.47-.41l.36-2.54c.59-.24 1.13-.56 1.62-.94l2.39.96c.22.08.47 0 .59-.22l1.92-3.32c.12-.22.07-.47-.12-.61l-2.01-1.58zM12 15.6c-1.98 0-3.6-1.62-3.6-3.6s1.62-3.6 3.6-3.6 3.6 1.62 3.6 3.6-1.62 3.6-3.6 3.6z",star:"M12 17.27L18.18 21l-1.64-7.03L22 9.24l-7.19-.61L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21z","star-border":"M22 9.24l-7.19-.62L12 2 9.19 8.63 2 9.24l5.46 4.73L5.82 21 12 17.27 18.18 21l-1.63-7.03L22 9.24zM12 15.4l-3.76 2.27 1-4.28-3.32-2.88 4.38-.38L12 6.1l1.71 4.04 4.38.38-3.32 2.88 1 4.28L12 15.4z","table-rows":"M22 7H2v2h20V7zm0 4H2v2h20v-2zm0 4H2v2h20v-2z","view-column":"M4 5v14h17V5H4zm12 2h3v10h-3V7zM6 7h3v10H6V7zm5 0h3v10h-3V7z",visibility:"M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z","visibility-off":"M12 7c2.76 0 5 2.24 5 5 0 .65-.13 1.26-.36 1.83l2.92 2.92c1.51-1.26 2.7-2.89 3.43-4.75-1.73-4.39-6-7.5-11-7.5-1.4 0-2.74.25-3.98.7l2.16 2.16C10.74 7.13 11.35 7 12 7zM2 4.27l2.28 2.28.46.46C3.08 8.3 1.78 10.02 1 12c1.73 4.39 6 7.5 11 7.5 1.55 0 3.03-.3 4.38-.84l.42.42L19.73 22 21 20.73 3.27 3 2 4.27zM7.53 9.8l1.55 1.55c-.05.21-.08.43-.08.65 0 1.66 1.34 3 3 3 .22 0 .44-.03.65-.08l1.55 1.55c-.67.33-1.41.53-2.2.53-2.76 0-5-2.24-5-5 0-.79.2-1.53.53-2.2zm4.31-.78l3.15 3.15.02-.16c0-1.66-1.34-3-3-3l-.17.01z",warning:"M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z","expand-more":"M16.59 8.59L12 13.17 7.41 8.59 6 10l6 6 6-6z",dashboard:"M3 13h8V3H3v10zm0 8h8v-6H3v6zm10 0h8V11h-8v10zm0-18v6h8V3h-8z","table-chart":"M10 10.02h5V21h-5zM17 21h3c1.1 0 2-.9 2-2v-9h-5v11zm3-18H5c-1.1 0-2 .9-2 2v3h19V5c0-1.1-.9-2-2-2zM3 19c0 1.1.9 2 2 2h3V10H3v9z",explore:"M12 10.9c-.61 0-1.1.49-1.1 1.1s.49 1.1 1.1 1.1c.61 0 1.1-.49 1.1-1.1s-.49-1.1-1.1-1.1zM12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm2.19 12.19L6 18l3.81-8.19L18 6l-3.81 8.19z",tune:"M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7zm14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z",widgets:"M13 13v8h8v-8h-8zM3 21h8v-8H3v8zM3 3v8h8V3H3zm13.66-1.31L11 7.34 16.66 13l5.66-5.66-5.66-5.65z",notifications:"M12 22c1.1 0 2-.9 2-2h-4a2 2 0 0 0 2 2zm6-6v-5c0-3.07-1.64-5.64-4.5-6.32V4c0-.83-.67-1.5-1.5-1.5s-1.5.67-1.5 1.5v.68C7.63 5.36 6 7.92 6 11v5l-2 2v1h16v-1l-2-2z",mail:"M20 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4-8 5-8-5V6l8 5 8-5v2z",chat:"M20 2H4c-1.1 0-1.99.9-1.99 2L2 22l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM6 9h12v2H6V9zm8 5H6v-2h8v2zm4-6H6V6h12v2z",folder:"M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z",description:"M14 2H6c-1.1 0-1.99.9-1.99 2L4 20c0 1.1.89 2 1.99 2H18c1.1 0 2-.9 2-2V8l-6-6zm2 16H8v-2h8v2zm0-4H8v-2h8v2zm-3-5V3.5L18.5 9H13z",code:"M9.4 16.6 4.8 12l4.6-4.6L8 6l-6 6 6 6 1.4-1.4zm5.2 0 4.6-4.6-4.6-4.6L16 6l6 6-6 6-1.4-1.4z",bolt:"M11 21h-1l1-7H7.5c-.58 0-.57-.32-.38-.66.19-.34.05-.08.07-.12C8.48 10.94 10.42 7.54 13 3h1l-1 7h3.5c.49 0 .56.33.47.51l-.07.15C12.96 17.55 11 21 11 21z",lock:"M18 8h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm-6 9c-1.1 0-2-.9-2-2s.9-2 2-2 2 .9 2 2-.9 2-2 2zm3.1-9H8.9V6c0-1.71 1.39-3.1 3.1-3.1 1.71 0 3.1 1.39 3.1 3.1v2z","lock-open":"M12 17c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm6-9h-1V6c0-2.76-2.24-5-5-5S7 3.24 7 6h1.9c0-1.71 1.39-3.1 3.1-3.1 1.71 0 3.1 1.39 3.1 3.1v2H6c-1.1 0-2 .9-2 2v10c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V10c0-1.1-.9-2-2-2zm0 12H6V10h12v10z","shopping-cart":"M7 18c-1.1 0-1.99.9-1.99 2S5.9 22 7 22s2-.9 2-2-.9-2-2-2zM1 2v2h2l3.6 7.59-1.35 2.45c-.16.28-.25.61-.25.96 0 1.1.9 2 2 2h12v-2H7.42c-.14 0-.25-.11-.25-.25l.03-.12.9-1.63h7.45c.75 0 1.41-.41 1.75-1.03l3.58-6.49A1.003 1.003 0 0 0 20 4H5.21l-.94-2H1zm16 16c-1.1 0-1.99.9-1.99 2s.89 2 1.99 2 2-.9 2-2-.9-2-2-2z",bookmark:"M17 3H7c-1.1 0-1.99.9-1.99 2L5 21l7-3 7 3V5c0-1.1-.9-2-2-2z",share:"M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92 1.61 0 2.92-1.31 2.92-2.92s-1.31-2.92-2.92-2.92z",print:"M19 8H5c-1.66 0-3 1.34-3 3v6h4v4h12v-4h4v-6c0-1.66-1.34-3-3-3zm-3 11H8v-5h8v5zm3-7c-.55 0-1-.45-1-1s.45-1 1-1 1 .45 1 1-.45 1-1 1zm-1-9H6v4h12V3z","thumb-up":"M1 21h4V9H1v12zm22-11c0-1.1-.9-2-2-2h-6.31l.95-4.57.03-.32c0-.41-.17-.79-.44-1.06L14.17 1 7.59 7.59C7.22 7.95 7 8.45 7 9v10c0 1.1.9 2 2 2h9c.83 0 1.54-.5 1.84-1.22l3.02-7.05c.09-.23.14-.47.14-.73v-2z","thumb-down":"M15 3H6c-.83 0-1.54.5-1.84 1.22l-3.02 7.05c-.09.23-.14.47-.14.73v2c0 1.1.9 2 2 2h6.31l-.95 4.57-.03.32c0 .41.17.79.44 1.06L9.83 23l6.59-6.59c.36-.36.58-.86.58-1.41V5c0-1.1-.9-2-2-2zm4 0v12h4V3h-4z",lightbulb:"M9 21c0 .5.4 1 1 1h4c.6 0 1-.5 1-1v-1H9v1zm3-19C8.1 2 5 5.1 5 9c0 2.4 1.2 4.5 3 5.7V17c0 .5.4 1 1 1h6c.6 0 1-.5 1-1v-2.3c1.8-1.3 3-3.4 3-5.7 0-3.9-3.1-7-7-7z",language:"M11.99 2C6.47 2 2 6.48 2 12s4.47 10 9.99 10C17.52 22 22 17.52 22 12S17.52 2 11.99 2zm6.93 6h-2.95a15.65 15.65 0 0 0-1.38-3.56A8.03 8.03 0 0 1 18.92 8zM12 4.04c.83 1.2 1.48 2.53 1.91 3.96h-3.82c.43-1.43 1.08-2.76 1.91-3.96zM4.26 14C4.1 13.36 4 12.69 4 12s.1-1.36.26-2h3.38c-.08.66-.14 1.32-.14 2 0 .68.06 1.34.14 2H4.26zm.82 2h2.95c.32 1.25.78 2.45 1.38 3.56A7.987 7.987 0 0 1 5.08 16zm2.95-8H5.08a7.987 7.987 0 0 1 4.33-3.56A15.65 15.65 0 0 0 8.03 8zM12 19.96c-.83-1.2-1.48-2.53-1.91-3.96h3.82c-.43 1.43-1.08 2.76-1.91 3.96zM14.34 14H9.66c-.09-.66-.16-1.32-.16-2 0-.68.07-1.35.16-2h4.68c.09.65.16 1.32.16 2 0 .68-.07 1.34-.16 2zm.25 5.56c.6-1.11 1.06-2.31 1.38-3.56h2.95a8.03 8.03 0 0 1-4.33 3.56zM16.36 14c.08-.66.14-1.32.14-2 0-.68-.06-1.34-.14-2h3.38c.16.64.26 1.31.26 2s-.1 1.36-.26 2h-3.38z",place:"M12 2C8.13 2 5 5.13 5 9c0 5.25 7 13 7 13s7-7.75 7-13c0-3.87-3.13-7-7-7zm0 9.5a2.5 2.5 0 0 1 0-5 2.5 2.5 0 0 1 0 5z",wifi:"m1 9 2 2c4.97-4.97 13.03-4.97 18 0l2-2C16.93 2.93 7.08 2.93 1 9zm8 8 3 3 3-3a4.237 4.237 0 0 0-6 0zm-4-4 2 2a7.074 7.074 0 0 1 10 0l2-2C15.14 9.14 8.87 9.14 5 13z",bluetooth:"M17.71 7.71 12 2h-1v7.59L6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 11 14.41V22h1l5.71-5.71-4.3-4.29 4.3-4.29zM13 5.83l1.88 1.88L13 9.59V5.83zm1.88 10.46L13 18.17v-3.76l1.88 1.88z",group:"M16 11c1.66 0 2.99-1.34 2.99-3S17.66 5 16 5c-1.66 0-3 1.34-3 3s1.34 3 3 3zm-8 0c1.66 0 2.99-1.34 2.99-3S9.66 5 8 5C6.34 5 5 6.34 5 8s1.34 3 3 3zm0 2c-2.33 0-7 1.17-7 3.5V19h14v-2.5c0-2.33-4.67-3.5-7-3.5zm8 0c-.29 0-.62.02-.97.05 1.16.84 1.97 1.97 1.97 3.45V19h6v-2.5c0-2.33-4.67-3.5-7-3.5z",work:"M20 6h-4V4c0-1.11-.89-2-2-2h-4c-1.11 0-2 .89-2 2v2H4c-1.11 0-1.99.89-1.99 2L2 19c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V8c0-1.11-.89-2-2-2zm-6 0h-4V4h4v2z",school:"M5 13.18v4L12 21l7-3.82v-4L12 17l-7-3.82zM12 3 1 9l11 6 9-4.91V17h2V9L12 3z","credit-card":"M20 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V6c0-1.11-.89-2-2-2zm0 14H4v-6h16v6zm0-10H4V6h16v2z","attach-file":"M16.5 6v11.5c0 2.21-1.79 4-4 4s-4-1.79-4-4V5a2.5 2.5 0 0 1 5 0v10.5c0 .55-.45 1-1 1s-1-.45-1-1V6H10v9.5a2.5 2.5 0 0 0 5 0V5c0-2.21-1.79-4-4-4S7 2.79 7 5v12.5c0 3.04 2.46 5.5 5.5 5.5s5.5-2.46 5.5-5.5V6h-1.5z",link:"M3.9 12c0-1.71 1.39-3.1 3.1-3.1h4V7H7c-2.76 0-5 2.24-5 5s2.24 5 5 5h4v-1.9H7c-1.71 0-3.1-1.39-3.1-3.1zM8 13h8v-2H8v2zm9-6h-4v1.9h4c1.71 0 3.1 1.39 3.1 3.1s-1.39 3.1-3.1 3.1h-4V17h4c2.76 0 5-2.24 5-5s-2.24-5-5-5z",flag:"M14.4 6 14 4H5v17h2v-7h5.6l.4 2h7V6z",label:"M17.63 5.84C17.27 5.33 16.67 5 16 5L5 5.01C3.9 5.01 3 5.9 3 7v10c0 1.1.9 1.99 2 1.99L16 19c.67 0 1.27-.33 1.63-.84L22 12l-4.37-6.16z",campaign:"M18 11v2h4v-2h-4zm-2 6.61c.96.71 2.21 1.65 3.2 2.39.4-.53.8-1.07 1.2-1.6-.99-.74-2.24-1.68-3.2-2.4-.4.54-.8 1.08-1.2 1.61zM20.4 5.6c-.4-.53-.8-1.07-1.2-1.6-.99.74-2.24 1.68-3.2 2.4.4.53.8 1.07 1.2 1.6.96-.72 2.21-1.65 3.2-2.4zM4 9c-1.1 0-2 .9-2 2v2c0 1.1.9 2 2 2h1v4h2v-4h1l5 3V6L8 9H4zm11.5 3c0-1.33-.58-2.53-1.5-3.35v6.69c.92-.81 1.5-2.01 1.5-3.34z",image:"M21 19V5c0-1.1-.9-2-2-2H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2zM8.5 13.5l2.5 3.01L14.5 12l4.5 6H5l3.5-4.5z",movie:"m18 4 2 4h-3l-2-4h-2l2 4h-3l-2-4H8l2 4H7L5 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V4h-4z","music-note":"M12 3v10.55c-.59-.34-1.27-.55-2-.55-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4V7h4V3h-6z",mic:"M12 14c1.66 0 2.99-1.34 2.99-3L15 5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.3-3c0 3-2.54 5.1-5.3 5.1S6.7 14 6.7 11H5c0 3.41 2.72 6.23 6 6.72V21h2v-3.28c3.28-.48 6-3.3 6-6.72h-1.7z",cloud:"M19.35 10.04A7.49 7.49 0 0 0 12 4C9.11 4 6.6 5.64 5.35 8.04A5.994 5.994 0 0 0 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96z",login:"M11 7 9.6 8.4l2.6 2.6H2v2h10.2l-2.6 2.6L11 17l5-5-5-5zm9 12h-8v2h8c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2h-8v2h8v14z",logout:"m17 7-1.41 1.41L18.17 11H8v2h10.17l-2.58 2.58L17 17l5-5zM4 5h8V3H4c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h8v-2H4V5z","account-circle":"M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 4c1.93 0 3.5 1.57 3.5 3.5S13.93 13 12 13s-3.5-1.57-3.5-3.5S10.07 6 12 6zm0 14c-2.03 0-4.43-.82-6.14-2.88a9.947 9.947 0 0 1 12.28 0C16.43 19.18 14.03 20 12 20z","content-copy":"M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z",help:"M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 17h-2v-2h2v2zm2.07-7.75-.9.92C13.45 12.9 13 13.5 13 15h-2v-.5c0-1.1.45-2.1 1.17-2.83l1.24-1.26c.37-.36.59-.86.59-1.41 0-1.1-.9-2-2-2s-2 .9-2 2H8c0-2.21 1.79-4 4-4s4 1.79 4 4c0 .88-.36 1.68-.93 2.25z",phone:"M6.62 10.79c1.44 2.83 3.76 5.14 6.59 6.59l2.2-2.2c.27-.27.67-.36 1.02-.24 1.12.37 2.33.57 3.57.57.55 0 1 .45 1 1V20c0 .55-.45 1-1 1-9.39 0-17-7.61-17-17 0-.55.45-1 1-1h3.5c.55 0 1 .45 1 1 0 1.25.2 2.45.57 3.57.11.35.03.74-.25 1.02l-2.2 2.2z",videocam:"M17 10.5V7c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1v10c0 .55.45 1 1 1h12c.55 0 1-.45 1-1v-3.5l4 4v-11l-4 4z","photo-camera":"M9 2 7.17 4H4c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2h-3.17L15 2H9zm3 15c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5z",map:"m20.5 3-.16.03L15 5.1 9 3 3.36 4.9c-.21.07-.36.25-.36.48V20.5c0 .28.22.5.5.5l.16-.03L9 18.9l6 2.1 5.64-1.9c.21-.07.36-.25.36-.48V3.5c0-.28-.22-.5-.5-.5zM15 19l-6-2.11V5l6 2.11V19z",construction:"m13.783 15.172 2.121-2.121 5.996 5.996-2.121 2.121zM17.5 10c1.93 0 3.5-1.57 3.5-3.5 0-.58-.16-1.12-.41-1.6l-2.7 2.7-1.49-1.49 2.7-2.7c-.48-.25-1.02-.41-1.6-.41C15.57 3 14 4.57 14 6.5c0 .41.08.8.21 1.16l-1.85 1.85-1.78-1.78.71-.71-1.41-1.41L12 3.49a3 3 0 0 0-4.24 0L4.22 7.03l1.41 1.41H2.81l-.71.71 3.54 3.54.71-.71V9.15l1.41 1.41.71-.71 1.78 1.78-7.41 7.41 2.12 2.12L16.34 9.79c.36.13.75.21 1.16.21z",science:"M19.8 18.4 14 10.67V6.5l1.35-1.69c.26-.33.03-.81-.39-.81H9.04c-.42 0-.65.48-.39.81L10 6.5v4.17L4.2 18.4c-.49.66-.02 1.6.8 1.6h14c.82 0 1.29-.94.8-1.6z",category:"M12 2l-5.5 9h11zM13 17.5a4.5 4.5 0 1 0 9 0 4.5 4.5 0 1 0-9 0zM3 13.5h8v8H3z",analytics:"M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zM9 17H7v-5h2v5zm4 0h-2v-3h2v3zm0-5h-2v-2h2v2zm4 5h-2V7h2v10z","format-paint":"M18 4V3c0-.55-.45-1-1-1H5c-.55 0-1 .45-1 1v4c0 .55.45 1 1 1h12c.55 0 1-.45 1-1V6h1v4H9v11c0 .55.45 1 1 1h2c.55 0 1-.45 1-1v-9h8V4h-3z",contrast:"M12 22c5.52 0 10-4.48 10-10S17.52 2 12 2 2 6.48 2 12s4.48 10 10 10zm1-17.93c3.94.49 7 3.85 7 7.93s-3.05 7.44-7 7.93V4.07z","view-module":"M14.67 5v6.5H9.33V5h5.34zm1 6.5H21V5h-5.33v6.5zm-1 7.5v-6.5H9.33V19h5.34zm1-6.5V19H21v-6.5h-5.33zm-7.34 0H3V19h5.33v-6.5zm0-1V5H3v6.5h5.33z","view-agenda":"M19 13H5c-1.1 0-2 .9-2 2v4c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2v-4c0-1.1-.9-2-2-2zm0-10H5c-1.1 0-2 .9-2 2v4c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2z","view-list":"M3 14h4v-4H3v4zm0 5h4v-4H3v4zM3 9h4V5H3v4zm5 5h13v-4H8v4zm0 5h13v-4H8v4zM8 5v4h13V5H8z",layers:"m11.99 18.54-7.37-5.73L3 14.07l9 7 9-7-1.63-1.27-7.38 5.74zM12 16l7.36-5.73L21 9l-9-7-9 7 1.63 1.27L12 16z",sort:"M3 18h6v-2H3v2zM3 6v2h18V6H3zm0 7h12v-2H3v2z",upload:"M5 20h14v-2H5v2zm0-10h4v6h6v-6h4l-7-7-7 7z",undo:"M12.5 8c-2.65 0-5.05.99-6.9 2.6L2 7v9h9l-3.62-3.62c1.39-1.16 3.16-1.88 5.12-1.88 3.54 0 6.55 2.31 7.6 5.5l2.37-.78C21.08 11.03 17.15 8 12.5 8z",redo:"M18.4 10.6C16.55 8.99 14.15 8 11.5 8c-4.65 0-8.58 3.03-9.96 7.22L3.9 16a8.002 8.002 0 0 1 7.6-5.5c1.95 0 3.73.72 5.12 1.88L13 16h9V7l-3.6 3.6z","zoom-in":"M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zm2.5-4h-2v2H9v-2H7V9h2V7h1v2h2v1z","zoom-out":"M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14zM7 9h5v1H7z",fullscreen:"M7 14H5v5h5v-2H7v-3zm-2-4h2V7h3V5H5v5zm12 7h-3v2h5v-5h-2v3zM14 5v2h3v3h2V5h-5z",archive:"m20.54 5.23-1.39-1.68C18.88 3.21 18.47 3 18 3H6c-.47 0-.88.21-1.16.55L3.46 5.23C3.17 5.57 3 6.02 3 6.5V19c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V6.5c0-.48-.17-.93-.46-1.27zM12 17.5 6.5 12H10v-2h4v2h3.5L12 17.5zM5.12 5l.81-1h12l.94 1H5.12z",inbox:"M19 3H4.99c-1.11 0-1.98.89-1.98 2L3 19c0 1.1.88 2 1.99 2H19c1.1 0 2-.9 2-2V5a2 2 0 0 0-2-2zm0 12h-4c0 1.66-1.35 3-3 3s-3-1.34-3-3H4.99V5H19v10z","push-pin":"M16 9V4h1c.55 0 1-.45 1-1s-.45-1-1-1H7c-.55 0-1 .45-1 1s.45 1 1 1h1v5c0 1.66-1.34 3-3 3v2h5.97v7l1 1 1-1v-7H19v-2c-1.66 0-3-1.34-3-3z","drag-indicator":"M11 18c0 1.1-.9 2-2 2s-2-.9-2-2 .9-2 2-2 2 .9 2 2zm-2-8c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0-6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm6 4c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zm0 2c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2zm0 6c-1.1 0-2 .9-2 2s.9 2 2 2 2-.9 2-2-.9-2-2-2z","open-in-new":"M19 19H5V5h7V3H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14c1.1 0 2-.9 2-2v-7h-2v7zM14 3v2h3.59l-9.83 9.83 1.41 1.41L19 6.41V10h2V3h-7z",event:"M17 12h-5v5h5v-5zM16 1v2H8V1H6v2H5c-1.11 0-1.99.9-1.99 2L3 19a2 2 0 0 0 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2h-1V1h-2zm3 18H5V8h14v11z",call:"M20.01 15.38c-1.23 0-2.42-.2-3.53-.56a.977.977 0 0 0-1.01.24l-1.57 1.97c-2.83-1.35-5.48-3.9-6.89-6.83l1.95-1.66c.27-.28.35-.67.24-1.02-.37-1.11-.56-2.3-.56-3.53 0-.54-.45-.99-.99-.99H4.19C3.65 3 3 3.24 3 3.99 3 13.28 10.73 21 20.01 21c.71 0 .99-.63.99-1.18v-3.45c0-.54-.45-.99-.99-.99z",forum:"M21 6h-2v9H6v2c0 .55.45 1 1 1h11l4 4V7c0-.55-.45-1-1-1zm-4 6V3c0-.55-.45-1-1-1H3c-.55 0-1 .45-1 1v14l4-4h10c.55 0 1-.45 1-1z","inventory-2":"M20 2H4c-1 0-2 .9-2 2v3.01c0 .72.43 1.34 1 1.69V20c0 1.1 1.1 2 2 2h14c.9 0 2-.9 2-2V8.7c.57-.35 1-.97 1-1.69V4c0-1.1-1-2-2-2zm-5 12H9v-2h6v2zm5-7H4V4h16v3z",insights:"M21 8c-1.45 0-2.26 1.44-1.93 2.51l-3.55 3.56c-.3-.09-.74-.09-1.04 0l-2.55-2.55C12.27 10.45 11.46 9 10 9c-1.45 0-2.27 1.44-1.93 2.52l-4.56 4.55C2.44 15.74 1 16.55 1 18c0 1.1.9 2 2 2 1.45 0 2.26-1.44 1.93-2.51l4.55-4.56c.3.09.74.09 1.04 0l2.55 2.55C12.73 16.55 13.54 18 15 18c1.45 0 2.27-1.44 1.93-2.52l3.56-3.55c1.07.33 2.51-.48 2.51-1.93 0-1.1-.9-2-2-2z","auto-awesome":"m19 9 1.25-2.75L23 5l-2.75-1.25L19 1l-1.25 2.75L15 5l2.75 1.25L19 9zm-7.5.5L9 4 6.5 9.5 1 12l5.5 2.5L9 20l2.5-5.5L17 12l-5.5-2.5zM19 15l-1.25 2.75L15 19l2.75 1.25L19 23l1.25-2.75L23 19l-2.75-1.25L19 15z","grid-view":"M3 3v8h8V3H3zm6 6H5V5h4v4zm-6 4v8h8v-8H3zm6 6H5v-4h4v4zm4-16v8h8V3h-8zm6 6h-4V5h4v4zm-6 4v8h8v-8h-8zm6 6h-4v-4h4v4z","filter-alt":"M4.25 5.61C6.27 8.2 10 13 10 13v6c0 .55.45 1 1 1h2c.55 0 1-.45 1-1v-6s3.72-4.8 5.74-7.39A.998.998 0 0 0 18.95 4H5.04c-.83 0-1.3.95-.79 1.61z","content-cut":"M9.64 7.64c.23-.5.36-1.05.36-1.64 0-2.21-1.79-4-4-4S2 3.79 2 6s1.79 4 4 4c.59 0 1.14-.13 1.64-.36L10 12l-2.36 2.36C7.14 14.13 6.59 14 6 14c-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4c0-.59-.13-1.14-.36-1.64L12 14l7 7h3v-1L9.64 7.64zM6 8c-1.1 0-2-.89-2-2s.9-2 2-2 2 .89 2 2-.9 2-2 2zm0 12c-1.1 0-2-.89-2-2s.9-2 2-2 2 .89 2 2-.9 2-2 2zm6-7.5c-.28 0-.5-.22-.5-.5s.22-.5.5-.5.5.22.5.5-.22.5-.5.5zM19 3l-6 6 2 2 7-7V3z","content-paste":"M19 2h-4.18C14.4.84 13.3 0 12 0c-1.3 0-2.4.84-2.82 2H5c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-7 0c.55 0 1 .45 1 1s-.45 1-1 1-1-.45-1-1 .45-1 1-1zm7 18H5V4h2v3h10V4h2v16z",reply:"M10 9V5l-7 7 7 7v-4.1c5 0 8.5 1.6 11 5.1-1-5-4-10-11-11z",drafts:"M21.99 8c0-.72-.37-1.35-.94-1.7L12 1 2.95 6.3C2.38 6.65 2 7.28 2 8v10c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2l-.01-10zM12 13 3.74 7.84 12 3l8.26 4.84L12 13z","bookmark-border":"M17 3H7c-1.1 0-1.99.9-1.99 2L5 21l7-3 7 3V5c0-1.1-.9-2-2-2zm0 15-5-2.18L7 18V5h10v13z",tag:"M20 10V8h-4V4h-2v4h-4V4H8v4H4v2h4v4H4v2h4v4h2v-4h4v4h2v-4h4v-2h-4v-4h4zm-6 4h-4v-4h4v4z","local-offer":"m21.41 11.58-9-9C12.05 2.22 11.55 2 11 2H4c-1.1 0-2 .9-2 2v7c0 .55.22 1.05.59 1.42l9 9c.36.36.86.58 1.41.58.55 0 1.05-.22 1.41-.59l7-7c.37-.36.59-.86.59-1.41 0-.55-.23-1.06-.59-1.42zM5.5 7C4.67 7 4 6.33 4 5.5S4.67 4 5.5 4 7 4.67 7 5.5 6.33 7 5.5 7z",terminal:"M20 4H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h16c1.1 0 2-.9 2-2V6a2 2 0 0 0-2-2zm0 14H4V8h16v10zm-2-1h-6v-2h6v2zM7.5 17l-1.41-1.41L8.67 13l-2.59-2.59L7.5 9l4 4-4 4z","rocket-launch":"M9.19 6.35c-2.04 2.29-3.44 5.58-3.57 5.89L2 10.69l4.05-4.05c.47-.47 1.15-.68 1.81-.55l1.33.26zM11.17 17s3.74-1.55 5.89-3.7c5.4-5.4 4.5-9.62 4.21-10.57-.95-.3-5.17-1.19-10.57 4.21C8.55 9.09 7 12.83 7 12.83L11.17 17zm6.48-2.19c-2.29 2.04-5.58 3.44-5.89 3.57L13.31 22l4.05-4.05c.47-.47.68-1.15.55-1.81l-.26-1.33zM9 18c0 .83-.34 1.58-.88 2.12C6.94 21.3 2 22 2 22s.7-4.94 1.88-6.12A2.996 2.996 0 0 1 9 18zm4-9c0-1.1.9-2 2-2s2 .9 2 2-.9 2-2 2-2-.9-2-2z","expand-less":"M12 8l-6 6 1.41 1.41L12 10.83l4.59 4.58L18 14z"});var Cn=t=>String(t).replace(/[_-]+/g," ").replace(/([a-z])([A-Z])/g,"$1 $2").replace(/\b\w/g,o=>o.toUpperCase()),va=t=>typeof t=="string"?{key:t,label:Cn(t)}:{label:t.label||Cn(t.key),...t},Fi=t=>{let o=(t||[]).find(n=>n&&typeof n=="object");return o?Object.keys(o).filter(n=>n!=="id").map(n=>({key:n,label:Cn(n),numeric:typeof o[n]=="number",sortable:!0})):[]},Di=(t,o,n)=>{let i=t||[],a=(i.length?i.map(va):Fi(o)).filter(l=>!l.hidden);if(!n||!n.length)return a;let r=new Set(n),s=a.filter(l=>!r.has(l.key));return s.length?s:a.slice(0,1)},Ln=(t,o)=>{let n=t==null||t==="",i=o==null||o==="";if(n&&i)return 0;if(n)return 1;if(i)return-1;if(typeof t=="number"&&typeof o=="number")return t-o;let a=+t,r=+o;return t!==""&&o!==""&&!Number.isNaN(a)&&!Number.isNaN(r)?a-r:String(t).localeCompare(String(o),void 0,{numeric:!0,sensitivity:"base"})},Mo=(t,o)=>o?typeof o.sortValue=="function"?o.sortValue(t):t==null?"":t[o.key]:"",Hi=(t,o,n)=>{if(!n)return t||[];let i=String(n).toLowerCase();return(t||[]).filter(a=>o.some(r=>{let s=Mo(a,r);return s!=null&&String(s).toLowerCase().includes(i)}))},Bi=(t,o,n,i)=>{if(!n)return t||[];let a=(o||[]).find(s=>s.key===n),r=i==="desc"?-1:1;return(t||[]).slice().sort((s,l)=>r*Ln(Mo(s,a),Mo(l,a)))},Pi=(t,o,n)=>{let i=Math.max(0,Math.floor(n)||0);if(!i)return t||[];let r=(Math.max(1,Math.floor(o)||1)-1)*i;return(t||[]).slice(r,r+i)},Ri=t=>{let o=new WeakMap,n=0;return(i,a)=>{if(typeof t=="function")return t(i,a);if(i!=null&&i.id!=null)return i.id;if(i&&typeof i=="object"){let r=o.get(i);return r==null&&(r=`row-${++n}`,o.set(i,r)),r}return a}},ya=t=>{if(typeof t=="number"&&!Number.isNaN(t))return t;let o=+t;return Number.isNaN(o)?null:o},xa=(t,o,n)=>{let i=n||o.aggregate;if(!i)return null;let a=[];for(let r of t||[]){let s=ya(Mo(r,o));s!=null&&a.push(s)}return i==="count"?(t||[]).length:a.length?i==="sum"?a.reduce((r,s)=>r+s,0):i==="avg"?a.reduce((r,s)=>r+s,0)/a.length:i==="min"?Math.min(...a):i==="max"?Math.max(...a):null:null},Vn=(t,o)=>{let n={};for(let i of o||[])i.aggregate&&(n[i.key]=xa(t,i,i.aggregate));return n},En=t=>t==null?"":typeof t!="number"?String(t):Number.isInteger(t)?t.toLocaleString():t.toLocaleString(void 0,{maximumFractionDigits:2}),Ti=(t,o,{expanded:n,idOf:i,cols:a}={})=>{let r=t||[],s=i||((c,p)=>c&&c.id!=null?c.id:p);if(!o)return r.map((c,p)=>({type:"row",id:s(c,p),row:c}));let l=new Map;for(let c of r){let p=c==null?"":c[o],m=p==null?"":String(p),g=l.get(m);g||(g=[],l.set(m,g)),g.push(c)}let d=[];for(let[c,p]of l){let m=!n||n.has(c);if(d.push({type:"group",id:`group:${c}`,key:c,label:c,count:p.length,rows:p,expanded:m,aggregates:Vn(p,a)}),m)for(let g=0;g<p.length;g++)d.push({type:"row",id:s(p[g],g),row:p[g],group:c,depth:1})}return d},An=(t,o)=>{let n=r=>{let s=r==null?"":String(r);return/[",\n\r]/.test(s)?`"${s.replace(/"/g,'""')}"`:s},i=(o||[]).map(r=>n(r.label)).join(","),a=(t||[]).map(r=>(o||[]).map(s=>n(Mo(r,s))).join(",")).join(`
`);return a?`${i}
${a}`:i},Fn=(t,o,n="text/csv;charset=utf-8")=>{let i=new Blob([o],{type:n}),a=URL.createObjectURL(i),r=document.createElement("a");r.href=a,r.download=t,r.rel="noopener",document.body.append(r),r.click(),r.remove(),URL.revokeObjectURL(a)},Dn=({rows:t=[],columns:o=[],hiddenColumns:n=[],filter:i="",sortBy:a="",sortDir:r="asc",sortMode:s="client",groupBy:l="",expanded:d,page:c=1,pageSize:p=0,paginationMode:m="client",rowCount:g=0,idOf:f}={})=>{let u=Di(o,t,n),C=t||[];s!=="server"&&(C=Hi(C,u,i),C=Bi(C,u,a,r));let h=(Math.floor(g)||0)>0?Math.floor(g):C.length,D=Ti(C,l,{expanded:d,idOf:f,cols:u}),B=m==="server"||!p?D:Pi(D,c,p),L=Vn(C,u);return{cols:u,list:C,filteredCount:h,items:D,visible:B,totals:L}};import{css as ka}from"../core/alacris.js";var z=ka`
  *, *::before, *::after { box-sizing: border-box; }
  :host {
    font-family: ${e.font.plain};
    font-optical-sizing: auto;
    font-synthesis: none;
    -webkit-tap-highlight-color: transparent;
  }
  :host([hidden]) { display: none !important; }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after {
      transition-duration: 0.01ms;
      animation-duration: 0.01ms;
      animation-iteration-count: 1;
    }
  }
  @media (hover: hover) and (pointer: fine) {
    :host, *, *::before, *::after {
      scrollbar-width: thin;
      scrollbar-color: ${e.scrollbar.thumb} ${e.scrollbar.track};
    }
    ::-webkit-scrollbar {
      inline-size: ${e.scrollbar.size};
      block-size: ${e.scrollbar.size};
    }
    ::-webkit-scrollbar-track {
      background: ${e.scrollbar.track};
    }
    ::-webkit-scrollbar-thumb {
      background-color: ${e.scrollbar.thumb};
      border-radius: ${e.scrollbar.radius};
      border: 2px solid transparent;
      background-clip: content-box;
    }
    ::-webkit-scrollbar-thumb:hover {
      background-color: ${e.scrollbar.thumbHover};
    }
    ::-webkit-scrollbar-thumb:active {
      background-color: ${e.scrollbar.thumbActive};
    }
    ::-webkit-scrollbar-corner {
      background: transparent;
    }
    ::-webkit-scrollbar-button {
      display: none;
      inline-size: 0;
      block-size: 0;
    }
  }
`,wa=t=>`
  @media (hover: hover) and (pointer: fine) {
    ${t} {
      scrollbar-width: thin;
      scrollbar-color: var(--ui-scrollbar-thumb) var(--ui-scrollbar-track);
    }
    ${t}::-webkit-scrollbar {
      inline-size: var(--ui-scrollbar-size);
      block-size: var(--ui-scrollbar-size);
    }
    ${t}::-webkit-scrollbar-track {
      background: var(--ui-scrollbar-track);
    }
    ${t}::-webkit-scrollbar-thumb {
      background-color: var(--ui-scrollbar-thumb);
      border-radius: var(--ui-scrollbar-radius);
      border: 2px solid transparent;
      background-clip: content-box;
    }
    ${t}::-webkit-scrollbar-thumb:hover {
      background-color: var(--ui-scrollbar-thumb-hover);
    }
    ${t}::-webkit-scrollbar-thumb:active {
      background-color: var(--ui-scrollbar-thumb-active);
    }
    ${t}::-webkit-scrollbar-corner {
      background: transparent;
    }
    ${t}::-webkit-scrollbar-button {
      display: none;
      inline-size: 0;
      block-size: 0;
    }
  }
`,X=t=>`
  ${t}:focus-visible {
    outline: var(--ui-focus-ring);
    outline-offset: var(--ui-focus-ring-offset);
  }
`,Hn=(t,{focus:o=t}={})=>`
  ${t}:hover .layer { opacity: var(--ui-state-hover); }
  ${o}:focus-visible .layer { opacity: var(--ui-state-focus); }
  ${t}:active .layer { opacity: var(--ui-state-pressed); }
`;import{define as za,html as Ii,svg as Sa,css as Ma,vars as Ca,effect as Oi}from"../core/alacris.js";var La="M3 3v18h18V3H3zm2 2h14v14H5V5z",qi=Ca("ui-icon",{size:"1.5rem"});za("ui-icon",{props:{name:"",label:"",size:""},styles:[z,Ma`
    :host {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      vertical-align: middle;
      inline-size: ${qi.size};
      block-size: ${qi.size};
      flex: none;
      color: inherit;
    }
    svg, ::slotted(svg) {
      display: block;
      inline-size: 100%;
      block-size: 100%;
      fill: currentColor;
    }
  `],setup({name:t,label:o,size:n},i){return Oi(()=>{o()?(i.setAttribute("role","img"),i.setAttribute("aria-label",o()),i.removeAttribute("aria-hidden")):(i.removeAttribute("role"),i.removeAttribute("aria-label"),i.setAttribute("aria-hidden","true"))}),Oi(()=>{n()?i.style.setProperty("--ui-icon-size",n()):i.style.removeProperty("--ui-icon-size")}),Ii`${()=>{zo();let a=t();if(!a)return Ii`<slot></slot>`;let r=So(a);return r||Ai(a),Sa`<svg viewBox="0 0 24 24" aria-hidden="true" data-icon=${r?a:"unknown"}><path d=${r||La}></path></svg>`}}`}});import{define as Va,html as Ea,css as Aa,effect as Ni}from"../core/alacris.js";var Wi=t=>t.replace(/[A-Z]/g,o=>"-"+o.toLowerCase());Va("ui-text",{props:{variant:"body-md",color:""},styles:[z,Aa`:host { display: block; margin: 0; }`],setup({variant:t,color:o},n){return Ni(()=>{let i=Wi(t());n.style.font=`var(--ui-type-${i})`,n.style.letterSpacing=`var(--ui-type-${i}-tracking)`}),Ni(()=>{o()?n.style.color=`var(--ui-color-${Wi(o())})`:n.style.removeProperty("color")}),Ea`<slot></slot>`}});import{define as Fa,html as Uo,css as Da,vars as Ha,computed as Ba,signal as ji}from"../core/alacris.js";var _e=Ha("ui-button",{height:"40px",padInline:e.space(6),gap:e.space(2),radius:e.radius.full,font:e.type.labelLg,tracking:e.tracking.labelLg,filledBg:e.color.primary,filledFg:e.color.onPrimary,tonalBg:e.color.secondaryContainer,tonalFg:e.color.onSecondaryContainer,outlinedFg:e.color.primary,outlineColor:e.color.outline,textFg:e.color.primary,elevatedBg:e.color.surfaceContainerLow,elevatedFg:e.color.primary}),Pa=Da`
  :host { display: inline-flex; vertical-align: middle; }
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: ${_e.gap};
    block-size: calc(${_e.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${_e.padInline};
    border: none;
    border-radius: ${_e.radius};
    font: ${_e.font};
    letter-spacing: ${_e.tracking};
    background: transparent;
    color: inherit;
    cursor: pointer;
    user-select: none;
    text-decoration: none;
    white-space: nowrap;
    transition: box-shadow ${e.duration.short4} ${e.easing.standard};
    --ui-icon-size: 1.125rem;
  }
  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  ${Hn(".control")}

  .filled { background: ${_e.filledBg}; color: ${_e.filledFg}; }
  .filled:hover { box-shadow: ${e.elevation[1]}; }
  .filled:active { box-shadow: none; }
  .tonal { background: ${_e.tonalBg}; color: ${_e.tonalFg}; }
  .outlined {
    color: ${_e.outlinedFg};
    border: 1px solid ${_e.outlineColor};
  }
  .text { color: ${_e.textFg}; padding-inline: ${e.space(3)}; }
  .elevated { background: ${_e.elevatedBg}; color: ${_e.elevatedFg}; box-shadow: ${e.elevation[1]}; }
  .elevated:hover { box-shadow: ${e.elevation[2]}; }
  .elevated:active { box-shadow: ${e.elevation[1]}; }

  /* Leading icon: 16dp start padding. Trailing icon: 16dp end padding. */
  .with-icon:not(.text) { padding-inline-start: ${e.space(4)}; }
  .with-trailing:not(.text) { padding-inline-end: ${e.space(4)}; }
  .text.with-icon { padding-inline-end: ${e.space(4)}; }
  .text.with-trailing { padding-inline-start: ${e.space(4)}; }

  .control:disabled, .control[aria-disabled="true"] {
    cursor: default;
    pointer-events: none;
    box-shadow: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .filled:disabled, .tonal:disabled, .elevated:disabled,
  .filled[aria-disabled="true"], .tonal[aria-disabled="true"], .elevated[aria-disabled="true"] {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
  .outlined:disabled, .outlined[aria-disabled="true"] {
    border-color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
`;Fa("ui-button",{props:{variant:"filled",disabled:!1,type:"button",href:"",target:""},styles:[z,Pa],setup({variant:t,disabled:o,type:n,href:i,target:a},r){let s=ji(!1),l=ji(!1),d=g=>f=>{let u=()=>g.set(f.assignedElements().length>0);f.addEventListener("slotchange",u),u()},c=Ba(()=>`control ${t()}${s()?" with-icon":""}${l()?" with-trailing":""}`),p=g=>{if(o()){g.preventDefault(),g.stopPropagation();return}!i()&&n()==="submit"&&r.closest("form")?.requestSubmit()},m=Uo`
      <span class="layer" aria-hidden="true"></span>
      <slot name="icon" ref=${d(s)}></slot>
      <slot></slot>
      <slot name="trailing" ref=${d(l)}></slot>`;return Uo`${()=>i()?Uo`<a part="control" class=${c} href=${i} target=${()=>a()||null}
                  aria-disabled=${()=>o()?"true":null} tabindex=${()=>o()?"-1":null}
                  @click=${p} ref=${g=>G(g,{disabled:o})}>${m}</a>`:Uo`<button part="control" class=${c} type="button" ?disabled=${o}
                  @click=${p} ref=${g=>G(g,{disabled:o})}>${m}</button>`}`}});import{define as Ra,html as Bn,css as Ta,vars as Ia,computed as _i}from"../core/alacris.js";var ft=Ia("ui-icon-button",{size:"40px",radius:e.radius.full,fg:e.color.onSurfaceVariant,selectedFg:e.color.primary,filledBg:e.color.primary,filledFg:e.color.onPrimary,tonalBg:e.color.secondaryContainer,tonalFg:e.color.onSecondaryContainer,outlineColor:e.color.outline}),Oa=Ta`
  :host { display: inline-flex; vertical-align: middle; }
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    inline-size: calc(${ft.size} + var(--ui-density, 0) * 4px);
    block-size: calc(${ft.size} + var(--ui-density, 0) * 4px);
    border: none;
    border-radius: ${ft.radius};
    background: transparent;
    color: ${ft.fg};
    cursor: pointer;
    user-select: none;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
  }
  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit; background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .standard[aria-pressed="true"] { color: ${ft.selectedFg}; }
  .filled { background: ${ft.filledBg}; color: ${ft.filledFg}; }
  .filled:not([aria-pressed="true"]).toggle { background: ${e.color.surfaceContainerHighest}; color: ${ft.selectedFg}; }
  .tonal { background: ${ft.tonalBg}; color: ${ft.tonalFg}; }
  .tonal:not([aria-pressed="true"]).toggle { background: ${e.color.surfaceContainerHighest}; color: ${e.color.onSurfaceVariant}; }
  .outlined { border: 1px solid ${ft.outlineColor}; }
  .outlined[aria-pressed="true"] { background: ${e.color.inverseSurface}; color: ${e.color.inverseOnSurface}; border-color: transparent; }

  .control:disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .filled:disabled, .tonal:disabled {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
  .outlined:disabled {
    border-color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
`;Ra("ui-icon-button",{props:{icon:"",selectedIcon:"",label:"",variant:"standard",toggle:!1,selected:!1,disabled:!1},styles:[z,Oa],setup({icon:t,selectedIcon:o,label:n,variant:i,toggle:a,selected:r,disabled:s},l){let d=_i(()=>`control ${i()}${a()?" toggle":""}`),c=_i(()=>a()&&r()&&o()||t());return Bn`
      <button part="control" class=${d} type="button" ?disabled=${s}
              aria-label=${()=>n()||t()||null}
              aria-pressed=${()=>a()?String(r()):null}
              @click=${()=>{a()&&(r.set(!r()),l.emit("change",{selected:r()}))}}
              ref=${m=>G(m,{disabled:s,centered:!0})}>
        <span class="layer" aria-hidden="true"></span>
        ${()=>c()?Bn`<ui-icon name=${c}></ui-icon>`:Bn`<slot></slot>`}
      </button>`}});import{define as qa,html as Ko,css as Na,vars as Wa,computed as ja}from"../core/alacris.js";var qe=Wa("ui-fab",{sizeSm:"40px",sizeMd:"56px",sizeLg:"96px",radiusSm:e.radius.md,radiusMd:e.radius.lg,radiusLg:e.radius.xl,font:e.type.labelLg,tracking:e.tracking.labelLg,primaryBg:e.color.primaryContainer,primaryFg:e.color.onPrimaryContainer,secondaryBg:e.color.secondaryContainer,secondaryFg:e.color.onSecondaryContainer,tertiaryBg:e.color.tertiaryContainer,tertiaryFg:e.color.onTertiaryContainer,surfaceBg:e.color.surfaceContainerHigh,surfaceFg:e.color.primary}),_a=Na`
  :host { display: inline-flex; vertical-align: middle; }
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: ${e.space(3)};
    block-size: calc(var(--_size) + var(--ui-density, 0) * 4px);
    min-inline-size: calc(var(--_size) + var(--ui-density, 0) * 4px);
    padding: 0;
    border: none;
    border-radius: var(--_radius);
    font: ${qe.font};
    letter-spacing: ${qe.tracking};
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    box-shadow: ${e.elevation[3]};
    transition: box-shadow ${e.duration.short4} ${e.easing.standard};
    --ui-icon-size: var(--_icon);
  }
  .control:hover { box-shadow: ${e.elevation[4]}; }
  .control:active { box-shadow: ${e.elevation[3]}; }
  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .sm { --_size: ${qe.sizeSm}; --_radius: ${qe.radiusSm}; --_icon: 1.5rem; }
  .md { --_size: ${qe.sizeMd}; --_radius: ${qe.radiusMd}; --_icon: 1.5rem; }
  .lg { --_size: ${qe.sizeLg}; --_radius: ${qe.radiusLg}; --_icon: 2.25rem; }
  .extended { padding-inline: ${e.space(4)} 20px; --_icon: 1.5rem; }

  .primary { background: ${qe.primaryBg}; color: ${qe.primaryFg}; }
  .secondary { background: ${qe.secondaryBg}; color: ${qe.secondaryFg}; }
  .tertiary { background: ${qe.tertiaryBg}; color: ${qe.tertiaryFg}; }
  .surface { background: ${qe.surfaceBg}; color: ${qe.surfaceFg}; }

  .control:disabled {
    cursor: default;
    pointer-events: none;
    box-shadow: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
`;qa("ui-fab",{props:{icon:"",label:"",accessibleLabel:"",variant:"primary",size:"md",disabled:!1},styles:[z,_a],setup({icon:t,label:o,accessibleLabel:n,variant:i,size:a,disabled:r},s){let l=ja(()=>`control ${i()} ${a()}${o()?" extended":""}`);return Ko`
      <button part="control" class=${l} type="button" ?disabled=${r}
              aria-label=${()=>o()||n()||t()||null}
              ref=${d=>G(d,{disabled:r})}>
        <span class="layer" aria-hidden="true"></span>
        ${()=>t()?Ko`<ui-icon name=${t}></ui-icon>`:Ko`<slot></slot>`}
        ${()=>o()?Ko`<span class="text">${o}</span>`:null}
      </button>`}});import{define as Ua,html as Ui,css as Ka,vars as Xa,effect as Ki,onCleanup as Ya}from"../core/alacris.js";var Se={bubbles:!1};var Xi=Xa("ui-fab-menu",{gap:e.space(4)}),Ga=Ka`
  :host {
    display: inline-flex;
    flex-direction: column-reverse;
    align-items: flex-end;
    gap: ${Xi.gap};
  }
  .actions {
    display: flex;
    flex-direction: column-reverse;
    align-items: flex-end;
    gap: ${Xi.gap};
  }
  .trigger { display: inline-flex; }
`;Ua("ui-fab-menu",{props:{open:!1,label:""},styles:[z,Ga],setup({open:t,label:o},n){let i=()=>n.querySelector('[slot="trigger"]'),a=()=>{let l=i();return l?.shadowRoot?.querySelector("button, a[href]")||l},r=()=>{let l=a();l&&(l.setAttribute("aria-haspopup","true"),l.setAttribute("aria-expanded",t.peek()?"true":"false"))};return n.addEventListener("click",l=>{let d=i();if(d&&l.composedPath().includes(d)){t.set(!t.peek());return}t.peek()&&n.contains(l.target)&&l.target!==n&&t.set(!1)}),Ki(()=>{t(),queueMicrotask(r)}),Ki(()=>{if(!t())return;let l=d=>{d.key==="Escape"&&(d.stopPropagation(),t.set(!1),a()?.focus?.())};return document.addEventListener("keydown",l,!0),()=>document.removeEventListener("keydown",l,!0)}),Ya(()=>{let l=a();l?.removeAttribute("aria-haspopup"),l?.removeAttribute("aria-expanded")}),Ui`
      <div class="trigger" part="trigger">
        <slot name="trigger"></slot>
      </div>
      ${ee(t,()=>Ui`
      <div class="actions" part="actions" role="group"
           aria-label=${()=>o()||"Actions"}>
        <slot></slot>
      </div>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2",onEntered:()=>n.emit("open",null,Se),onExited:()=>n.emit("close",null,Se)})}`}});import{define as Ja,html as Qa,css as Za,vars as es}from"../core/alacris.js";var Yi=es("ui-button-group",{radius:e.radius.full,divider:e.color.outlineVariant}),ts=Za`
  :host { display: inline-flex; vertical-align: middle; }
  .group {
    display: inline-flex;
    align-items: stretch;
    gap: 1px;
    background: ${Yi.divider};
    border-radius: ${Yi.radius};
    overflow: hidden;
  }
  ::slotted(ui-button) { --ui-button-radius: 0; }
`;Ja("ui-button-group",{props:{label:""},styles:[z,ts],setup({label:t}){return Qa`
      <div class="group" part="group" role="group"
           aria-label=${()=>t()||null}>
        <slot></slot>
      </div>`}});import{define as fs,html as ms,css as gs,vars as bs,computed as hs,onCleanup as $s}from"../core/alacris.js";import{define as ss,html as Gi,css as ls,vars as cs,effect as ds,onCleanup as ps}from"../core/alacris.js";import{define as os,html as Pn,css as ns,vars as is,effect as rs}from"../core/alacris.js";var Ft=is("ui-menu-item",{height:"48px",padInline:e.space(3),gap:e.space(3),font:e.type.bodyLg,tracking:e.tracking.bodyLg,fg:e.color.onSurface,iconFg:e.color.onSurfaceVariant,trailingFg:e.color.onSurfaceVariant,dangerFg:e.color.error}),as=ns`
  :host { display: block; outline: none; }
  :host([aria-disabled="true"]) { pointer-events: none; }
  ${X(":host")}
  :host(:focus-visible) { outline-offset: -2px; }
  .control {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    gap: ${Ft.gap};
    min-block-size: calc(${Ft.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${Ft.padInline};
    font: ${Ft.font};
    letter-spacing: ${Ft.tracking};
    color: ${Ft.fg};
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    --ui-icon-size: 1.5rem;
  }
  .danger { color: ${Ft.dangerFg}; }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  :host(:focus-visible) .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }
  .leading { display: inline-flex; color: ${Ft.iconFg}; }
  .danger .leading { color: inherit; }
  .label { flex: 1; }
  .trailing {
    display: inline-flex;
    color: ${Ft.trailingFg};
    font: ${e.type.labelMd};
    letter-spacing: ${e.tracking.labelMd};
  }
  :host([aria-disabled="true"]) .control {
    cursor: default;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;os("ui-menu-item",{props:{value:"",icon:"",disabled:!1,danger:!1},styles:[z,as],setup({value:t,icon:o,disabled:n,danger:i},a){a.setAttribute("role","menuitem"),a.hasAttribute("tabindex")||(a.tabIndex=-1),rs(()=>{n()?a.setAttribute("aria-disabled","true"):a.removeAttribute("aria-disabled")});let r=()=>{n()||a.emit("ui-menu-select",{value:t()})};return a.addEventListener("click",r),a.addEventListener("keydown",s=>{(s.key==="Enter"||s.key===" ")&&(s.preventDefault(),r())}),Pn`
      <div part="control" class=${()=>`control${i()?" danger":""}`}
           ref=${s=>G(s,{disabled:n})}>
        <span class="layer" aria-hidden="true"></span>
        <span class="leading" aria-hidden="true">
          ${()=>o()?Pn`<ui-icon name=${o}></ui-icon>`:Pn`<slot name="icon"></slot>`}
        </span>
        <span class="label"><slot></slot></span>
        <span class="trailing"><slot name="trailing"></slot></span>
      </div>`}});var Co=cs("ui-menu",{bg:e.color.surfaceContainer,radius:e.radius.xs,minWidth:"112px",maxWidth:"280px",elevation:e.elevation[2]}),us=ls`
  :host { display: inline-block; }
  .anchor { display: contents; }
  .panel {
    position: fixed;
    /* Physical on purpose: util/position.js writes viewport left/top. A
       logical inset would become right: 0 in RTL and pin the panel there. */
    left: 0;
    top: 0;
    z-index: ${e.z.popup};
    min-inline-size: ${Co.minWidth};
    max-inline-size: ${Co.maxWidth};
    padding-block: ${e.space(2)};
    background: ${Co.bg};
    border-radius: ${Co.radius};
    box-shadow: ${Co.elevation};
    overflow-y: auto;
    max-block-size: calc(100vh - 16px);
    max-block-size: calc(100dvh - 16px);
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] { margin: 0; inset: auto; border: none; padding-inline: 0; color: inherit; }
`;ss("ui-menu",{props:{open:!1,placement:"bottom-start"},styles:[z,us],setup({open:t,placement:o},n){let i=null,a=null,r=null,s=()=>i?.assignedElements()[0]||n,l=f=>{if(!f||f===n)return null;let u=f.shadowRoot?.querySelector('button, a[href], [role="button"]');if(u)return u;let C=f.localName==="ui-tooltip"?f.firstElementChild:null;return C&&l(C)||f},d=()=>{let f=l(s());f&&(f.setAttribute("aria-haspopup","menu"),f.setAttribute("aria-expanded",t.peek()?"true":"false"))},c=()=>{t.peek()&&(t.set(!1),(l(s())||s()).focus?.())};n.addEventListener("keydown",f=>{t.peek()&&(f.key==="Escape"?(f.stopPropagation(),c()):f.key==="Tab"&&c())}),n.addEventListener("ui-menu-select",f=>{f.stopPropagation(),n.emit("select",{value:f.detail.value}),c()}),ds(()=>{if(d(),!t())return;r=Oe(n,{items:()=>(n.shadowRoot?.querySelector(".panel > slot")?.assignedElements({flatten:!0})||[]).filter(D=>D.localName==="ui-menu-item"),listenOn:document,orientation:"vertical",skip:h=>h.disabled}),queueMicrotask(()=>{t.peek()&&r?.focus(0)});let u=h=>{h.composedPath().includes(n)||c()},C=h=>{h.key==="Escape"?(h.stopPropagation(),c()):h.key==="Tab"&&c()};return document.addEventListener("pointerdown",u),document.addEventListener("keydown",C),()=>{document.removeEventListener("pointerdown",u),document.removeEventListener("keydown",C),r?.destroy(),r=null,a?.(),a=null}}),ps(()=>a?.());let p=f=>Re(f,s(),{placement:o()}),m=f=>{a?.(),a=p(f),queueMicrotask(()=>{if(!(!f.isConnected||!t.peek())){try{f.showPopover?.()}catch{f.removeAttribute("popover")}a?.(),a=p(f)}})};return Gi`
      <span class="anchor" @click=${()=>t.set(!t())}>
        <slot name="anchor" ref=${f=>{i=f,f.addEventListener("slotchange",d),d()}}></slot>
      </span>
      ${ee(t,()=>Gi`
      <div class="panel" part="panel" popover="manual" role="menu" ref=${m}>
        <slot></slot>
      </div>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2",enterEasing:"emphasizedDecelerate",exitEasing:"emphasizedAccelerate",onEntered:()=>n.emit("open",null,Se),onExited:()=>n.emit("close",null,Se)})}`}});var Je=bs("ui-split-button",{height:"40px",padInline:"20px",radius:e.radius.full,font:e.type.labelLg,tracking:e.tracking.labelLg,filledBg:e.color.primary,filledFg:e.color.onPrimary,tonalBg:e.color.secondaryContainer,tonalFg:e.color.onSecondaryContainer,outlinedFg:e.color.primary,outlineColor:e.color.outline,elevatedBg:e.color.surfaceContainerLow,elevatedFg:e.color.primary,divider:e.color.outlineVariant}),vs=gs`
  :host { display: inline-flex; vertical-align: middle; }
  .group {
    display: inline-flex;
    align-items: stretch;
    block-size: calc(${Je.height} + var(--ui-density, 0) * 4px);
    border-radius: ${Je.radius};
    overflow: hidden;
    font: ${Je.font};
    letter-spacing: ${Je.tracking};
  }
  .action, .chevron {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin: 0;
    border: none;
    background: transparent;
    color: inherit;
    cursor: pointer;
    user-select: none;
  }
  ${X(".action")}
  ${X(".chevron")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .action:hover .layer, .chevron:hover .layer { opacity: ${e.state.hover}; }
  .action:focus-visible .layer, .chevron:focus-visible .layer { opacity: ${e.state.focus}; }
  .action:active .layer, .chevron:active .layer { opacity: ${e.state.pressed}; }

  .action {
    gap: ${e.space(2)};
    padding-inline: ${Je.padInline} ${e.space(3)};
    --ui-icon-size: 1.125rem;
  }
  .chevron {
    padding-inline: ${e.space(2)} ${e.space(3)};
    border-inline-start: 1px solid ${Je.divider};
    --ui-icon-size: 1.5rem;
  }

  .filled { background: ${Je.filledBg}; color: ${Je.filledFg}; }
  .tonal { background: ${Je.tonalBg}; color: ${Je.tonalFg}; }
  .outlined {
    color: ${Je.outlinedFg};
    box-shadow: inset 0 0 0 1px ${Je.outlineColor};
    background: transparent;
  }
  .elevated {
    background: ${Je.elevatedBg};
    color: ${Je.elevatedFg};
    box-shadow: ${e.elevation[1]};
  }

  .disabled { pointer-events: none; }
  .filled.disabled, .tonal.disabled, .elevated.disabled {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    box-shadow: none;
  }
  .outlined.disabled {
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    box-shadow: inset 0 0 0 1px color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
  .group ui-menu { display: contents; }
`;fs("ui-split-button",{props:{variant:"filled",disabled:!1},styles:[z,vs],setup({variant:t,disabled:o},n){let i=hs(()=>`group ${t()}${o()?" disabled":""}`),a=r=>{r.stopPropagation(),n.emit("select",{value:r.detail.value});let s=n.shadowRoot?.querySelector("ui-menu");s&&(s.open=!1)};return n.addEventListener("ui-menu-select",a),$s(()=>n.removeEventListener("ui-menu-select",a)),ms`
      <div class=${i} part="group" role="group">
        <button part="action" class="action" type="button" ?disabled=${o}
                ref=${r=>G(r,{disabled:o})}>
          <span class="layer" aria-hidden="true"></span>
          <slot name="icon"></slot>
          <slot></slot>
        </button>
        <ui-menu>
          <button slot="anchor" part="chevron" class="chevron" type="button"
                  ?disabled=${o} aria-label="More actions"
                  ref=${r=>G(r,{disabled:o})}>
            <span class="layer" aria-hidden="true"></span>
            <ui-icon name="arrow-drop-down"></ui-icon>
          </button>
          <slot name="menu"></slot>
        </ui-menu>
      </div>`}});import{define as ys,html as Ji,css as xs,vars as ks}from"../core/alacris.js";var It=ks("ui-toggle-button",{height:"40px",radius:e.radius.full,bg:e.color.surface,fg:e.color.onSurface,selectedBg:e.color.secondaryContainer,selectedFg:e.color.onSecondaryContainer,font:e.type.labelLg,tracking:e.tracking.labelLg}),ws=xs`
  :host { display: inline-flex; vertical-align: middle; flex: 1; --_dir: 1; }
  :host(:dir(rtl)) { --_dir: -1; }
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    inline-size: 100%;
    block-size: calc(${It.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(3)};
    border: none;
    border-radius: ${It.radius};
    background: ${It.bg};
    color: ${It.fg};
    font: ${It.font};
    letter-spacing: ${It.tracking};
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
    --ui-icon-size: 1.125rem;
  }
  /* Reserve the check slot at all times so toggling never resizes the segment
     or shifts sibling segments and adjacent controls. */
  .lead {
    position: relative;
    display: inline-grid;
    place-items: center;
    inline-size: 1.125rem;
    min-inline-size: 0;
    block-size: 1.125rem;
    margin-inline-end: ${e.space(2)};
    overflow: hidden;
    opacity: 0;
    pointer-events: none;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .lead.on {
    opacity: 1;
    pointer-events: auto;
  }
  .lead ui-icon {
    grid-area: 1 / 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    transition: opacity ${e.duration.short3} ${e.easing.standard};
  }
  .label {
    display: inline-flex;
    align-items: center;
  }
  /* While idle without a custom icon, optically centre the label across the
     reserved check slot using a compositor-only translate. */
  .lead:not(.on) + .label {
    translate: calc(var(--_dir, 1) * (1.125rem + ${e.space(2)}) / -2) 0;
  }
  @media (prefers-reduced-motion: no-preference) {
    .lead ui-icon {
      transition: opacity ${e.duration.short3} ${e.easing.standard},
                  scale ${e.duration.short3} ${e.easing.emphasized};
    }
    .label {
      transition: translate ${e.duration.short4} ${e.easing.emphasized};
    }
  }
  .lead .check-glyph {
    opacity: 0;
    scale: 0.5;
    pointer-events: none;
  }
  .lead .check-glyph.on {
    opacity: 1;
    scale: 1;
    pointer-events: auto;
  }
  .lead .custom-glyph {
    opacity: 1;
    scale: 1;
    pointer-events: auto;
  }
  .lead .custom-glyph.off {
    opacity: 0;
    scale: 0.5;
    pointer-events: none;
  }

  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .control[aria-pressed="true"] {
    background: ${It.selectedBg};
    color: ${It.selectedFg};
  }

  .control:disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control:disabled[aria-pressed="true"] {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
`;ys("ui-toggle-button",{props:{value:"",selected:!1,disabled:!1,icon:""},styles:[z,ws],setup({value:t,selected:o,disabled:n,icon:i},a){let r=()=>{n()||a.emit("ui-toggle",{value:t()})},s=()=>o(),l=()=>!!i(),d=()=>s()||l();return Ji`
      <button part="control" class="control" type="button" ?disabled=${n}
              aria-pressed=${()=>String(o())}
              @click=${r} ref=${c=>G(c,{disabled:n})}>
        <span class="layer" aria-hidden="true"></span>
        <span class=${()=>`lead${d()?" on":""}`}>
          <ui-icon class=${()=>`check-glyph${s()?" on":""}`}
                   name="check"></ui-icon>
          ${()=>l()?Ji`<ui-icon class=${()=>`custom-glyph${s()?" off":""}`}
                           name=${i}></ui-icon>`:null}
        </span>
        <span class="label"><slot></slot></span>
      </button>`}});import{define as zs,html as Ss,css as Ms,vars as Cs,effect as Qi,untrack as Zi}from"../core/alacris.js";var Rn=Cs("ui-toggle-group",{radius:e.radius.full,outlineColor:e.color.outline}),Ls=Ms`
  :host { display: inline-flex; vertical-align: middle; }
  .group {
    display: inline-flex;
    align-items: stretch;
    gap: 1px;
    border: 1px solid ${Rn.outlineColor};
    background: ${Rn.outlineColor};
    border-radius: ${Rn.radius};
    overflow: hidden;
  }
  ::slotted(ui-toggle-button) { --ui-toggle-button-radius: 0; flex: 1; }
`;zs("ui-toggle-group",{props:{value:"",multi:!1,disabled:!1,label:""},styles:[z,Ls],setup({value:t,multi:o,disabled:n,label:i},a){let r=()=>[...a.querySelectorAll("ui-toggle-button")],s=()=>{let c=t();if(Array.isArray(c))return c;if(typeof c=="string"&&c.trim().startsWith("["))try{return JSON.parse(c)}catch{return[]}return c==null||c===""?[]:[c]},l=()=>{let c=s();for(let p of r())p.selected=c.includes(p.value)};Qi(l),queueMicrotask(()=>Zi(l));let d=null;return Qi(()=>{if(n()){if(d)return;d=new Set;for(let c of r())c.disabled||(c.disabled=!0,d.add(c))}else if(d){for(let c of d)c.disabled=!1;d=null}}),a.addEventListener("ui-toggle",c=>{if(c.stopPropagation(),n())return;let p=c.detail.value,m;if(o()){let g=s();m=g.includes(p)?g.filter(f=>f!==p):[...g,p]}else m=s().includes(p)?"":p;t.set(m),a.emit("change",{value:m})}),Ss`
      <div class="group" part="group" role="group"
           aria-label=${()=>i()||null}
           aria-disabled=${()=>n()?"true":null}>
        <slot @slotchange=${()=>Zi(l)}></slot>
      </div>`}});import{define as Vs,html as er,svg as Es,css as As,vars as Fs,computed as tr}from"../core/alacris.js";var Ue=Fs("ui-checkbox",{target:"40px",boxSize:"18px",radius:e.radius.xs,outlineColor:e.color.onSurfaceVariant,bg:e.color.primary,markFg:e.color.onPrimary,labelFg:e.color.onSurface}),Ds=As`
  :host { display: inline-flex; }
  label {
    display: inline-flex;
    align-items: center;
    cursor: pointer;
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${Ue.labelFg};
    user-select: none;
  }
  label.disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control {
    position: relative;
    isolation: isolate;
    flex: none;
    display: grid;
    place-items: center;
    inline-size: max(${Ue.boxSize}, calc(${Ue.target} + var(--ui-density, 0) * 4px));
    block-size: max(${Ue.boxSize}, calc(${Ue.target} + var(--ui-density, 0) * 4px));
    padding: 0;
    border: none;
    border-radius: ${e.radius.full};
    background: transparent;
    color: ${Ue.outlineColor};
    cursor: pointer;
  }
  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .box {
    position: relative;
    inline-size: ${Ue.boxSize};
    block-size: ${Ue.boxSize};
    border-radius: ${Ue.radius};
    display: grid;
    place-items: center;
    overflow: hidden;
    color: ${Ue.markFg};
    box-shadow: inset 0 0 0 2px ${Ue.outlineColor};
    transition: background-color ${e.duration.short2} ${e.easing.standard},
                box-shadow ${e.duration.short2} ${e.easing.standard};
  }
  .box svg {
    display: block;
    inline-size: ${Ue.boxSize};
    block-size: ${Ue.boxSize};
  }
  .control[aria-checked="true"],
  .control[aria-checked="mixed"] { color: ${Ue.bg}; }
  .control[aria-checked="true"] .box,
  .control[aria-checked="mixed"] .box {
    background: ${Ue.bg};
    box-shadow: none;
  }

  .control:disabled { cursor: default; pointer-events: none; }
  .control:disabled .box {
    box-shadow: inset 0 0 0 2px color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control:disabled[aria-checked="true"] .box,
  .control:disabled[aria-checked="mixed"] .box {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    box-shadow: none;
    color: ${e.color.surface};
  }
`;Vs("ui-checkbox",{formAssociated:!0,props:{checked:!1,indeterminate:!1,disabled:!1,label:"",name:"",value:"on"},styles:[z,Ds],setup({checked:t,indeterminate:o,disabled:n,label:i,name:a,value:r},s){ze(s,{name:a,value:r,checked:t,disabled:n});let l=tr(()=>o()?"mixed":String(t())),d=tr(()=>t()||o());return er`
      <label class=${()=>n()?"disabled":null}>
        <button part="control" class="control" type="button" role="checkbox"
                aria-checked=${l} ?disabled=${n}
                aria-labelledby=${()=>i()?"label":null}
                @click=${()=>{n()||(o.set(!1),t.set(!t()),s.emit("change",{checked:t(),indeterminate:!1}))}}
                ref=${p=>G(p,{disabled:n,centered:!0})}>
          <span class="layer" aria-hidden="true"></span>
          <span part="box" class="box" aria-hidden="true">
            ${ee(d,()=>Es`
                <svg viewBox="0 0 18 18" aria-hidden="true">
                  <path fill="none" stroke="currentColor" stroke-width="2"
                        stroke-linecap="round" stroke-linejoin="round"
                        d=${()=>o()?"M4 9h10":"M4 9.8l3.2 3.2 7.2-7.2"}></path>
                </svg>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2"})}
          </span>
        </button>
        ${()=>i()?er`<span id="label" part="label">${i}</span>`:null}
      </label>`}});import{define as Hs,html as Tn,css as Bs,vars as Ps}from"../core/alacris.js";var rt=Ps("ui-radio",{target:"40px",circleSize:"20px",outlineColor:e.color.onSurfaceVariant,checkedColor:e.color.primary,labelFg:e.color.onSurface}),Rs=Bs`
  :host { display: inline-flex; outline: none; }
  label {
    display: inline-flex;
    align-items: center;
    cursor: pointer;
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${rt.labelFg};
    user-select: none;
  }
  label.disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control {
    position: relative;
    isolation: isolate;
    flex: none;
    display: grid;
    place-items: center;
    inline-size: max(${rt.circleSize}, calc(${rt.target} + var(--ui-density, 0) * 4px));
    block-size: max(${rt.circleSize}, calc(${rt.target} + var(--ui-density, 0) * 4px));
    padding: 0;
    border: none;
    border-radius: ${e.radius.full};
    background: transparent;
    color: ${rt.outlineColor};
    cursor: pointer;
  }
  ${X(".control")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .circle {
    inline-size: ${rt.circleSize};
    block-size: ${rt.circleSize};
    border: 2px solid ${rt.outlineColor};
    border-radius: ${e.radius.full};
    display: grid;
    place-items: center;
    transition: border-color ${e.duration.short2} ${e.easing.standard};
  }
  .control[aria-checked="true"] { color: ${rt.checkedColor}; }
  .control[aria-checked="true"] .circle { border-color: ${rt.checkedColor}; }
  .dot {
    inline-size: 10px;
    block-size: 10px;
    border-radius: ${e.radius.full};
    background: ${rt.checkedColor};
  }

  .control:disabled { cursor: default; pointer-events: none; }
  .control:disabled .circle {
    border-color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control:disabled .dot {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;Hs("ui-radio",{props:{value:"",checked:!1,disabled:!1,label:""},styles:[z,Rs],setup({value:t,checked:o,disabled:n,label:i},a){let r=null;return a.focus=l=>r?.focus(l),a.addEventListener("focus",()=>r?.focus()),Tn`
      <label class=${()=>n()?"disabled":null}>
        <button part="control" class="control" type="button" role="radio"
                tabindex="-1"
                aria-checked=${()=>String(o())} ?disabled=${n}
                aria-labelledby=${()=>i()?"label":null}
                @click=${()=>{n()||a.emit("ui-radio-select",{value:t()})}}
                ref=${l=>{r=l,G(l,{disabled:n,centered:!0})}}>
          <span class="layer" aria-hidden="true"></span>
          <span part="circle" class="circle" aria-hidden="true">
            ${ee(o,()=>Tn`<span class="dot"></span>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2"})}
          </span>
        </button>
        ${()=>i()?Tn`<span id="label">${i}</span>`:null}
      </label>`}});import{define as Ts,html as Is,css as Os,vars as qs,effect as or,onCleanup as Ns,untrack as nr}from"../core/alacris.js";var Ws=qs("ui-radio-group",{gap:e.space(1)}),js=Os`
  :host { display: inline-flex; }
  .group { display: flex; flex-direction: column; gap: ${Ws.gap}; }
  :host([orientation="horizontal"]) .group { flex-direction: row; gap: ${e.space(4)}; }
`;Ts("ui-radio-group",{formAssociated:!0,props:{value:"",name:"",label:"",disabled:!1,orientation:"vertical"},styles:[z,js],setup({value:t,name:o,label:n,disabled:i},a){ze(a,{name:o,value:t,disabled:i});let r=()=>[...a.querySelectorAll("ui-radio")],s=()=>{let p=t(),m=r(),g=m.find(f=>f.value===p&&!f.disabled)||m.find(f=>!f.disabled);for(let f of m)f.checked=f.value===p,f.tabIndex=f===g?0:-1};or(s),queueMicrotask(()=>nr(s));let l=null;or(()=>{if(i()){if(l)return;l=new Set;for(let p of r())p.disabled||(p.disabled=!0,l.add(p))}else if(l){for(let p of l)p.disabled=!1;l=null}});let d=p=>{i()||p===t()||(t.set(p),a.emit("change",{value:p}))},c=Oe(a,{selector:"ui-radio",orientation:"both",skip:p=>p.disabled,onMove:p=>d(p.value)});return Ns(()=>c.destroy()),a.addEventListener("ui-radio-select",p=>{p.stopPropagation(),d(p.detail.value)}),Is`
      <div class="group" part="group" role="radiogroup"
           aria-label=${()=>n()||null}
           aria-disabled=${()=>i()?"true":null}>
        <slot @slotchange=${()=>nr(s)}></slot>
      </div>`}});import{define as _s,html as Xo,css as Us,vars as Ks}from"../core/alacris.js";var vt=Ks("ui-switch",{trackWidth:"52px",trackHeight:"32px",trackBg:e.color.surfaceContainerHighest,trackBgChecked:e.color.primary,trackOutline:e.color.outline,handleBg:e.color.outline,handleBgChecked:e.color.onPrimary,iconFg:e.color.surfaceContainerHighest,iconFgChecked:e.color.onPrimaryContainer}),Xs=Us`
  :host { display: inline-flex; }
  label {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(3)};
    cursor: pointer;
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${e.color.onSurface};
    user-select: none;
  }
  .control {
    position: relative;
    flex: none;
    inline-size: ${vt.trackWidth};
    block-size: ${vt.trackHeight};
    border: 2px solid ${vt.trackOutline};
    border-radius: ${e.radius.full};
    background: ${vt.trackBg};
    cursor: pointer;
    padding: 0;
    overflow: visible;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                border-color ${e.duration.short4} ${e.easing.standard};
  }
  ${X(".control")}
  .control[aria-checked="true"] {
    background: ${vt.trackBgChecked};
    border-color: ${vt.trackBgChecked};
  }
  .handle {
    position: absolute;
    inset-block-start: 50%;
    inset-inline-start: 6px;
    translate: 0 -50%;
    inline-size: 16px;
    block-size: 16px;
    border-radius: ${e.radius.full};
    background: ${vt.handleBg};
    display: grid;
    place-items: center;
    color: ${vt.iconFg};
    --ui-icon-size: 12px;
    transition: translate ${e.duration.medium2} ${e.easing.emphasizedOvershoot},
                inline-size ${e.duration.medium1} ${e.easing.standard},
                block-size ${e.duration.medium1} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .handle::after {
    content: '';
    position: absolute;
    inset: 50%;
    width: 40px;
    height: 40px;
    margin: -20px;
    border-radius: 50%;
    background: currentColor;
    opacity: 0;
    pointer-events: none;
    z-index: -1;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .handle::after { opacity: ${e.state.hover}; }
  .control:focus-visible .handle::after { opacity: ${e.state.focus}; }
  .control:active .handle::after { opacity: ${e.state.pressed}; }
  .control:hover:not([aria-checked="true"]) .handle { background: ${e.color.onSurface}; }
  .control[aria-checked="true"]:hover .handle { background: ${e.color.primaryContainer}; }
  .control[aria-checked="true"] .handle {
    translate: 16px -50%;
    inline-size: 24px;
    block-size: 24px;
    background: ${vt.handleBgChecked};
    color: ${vt.iconFgChecked};
    --ui-icon-size: 16px;
  }
  .control:active:not([aria-checked="true"]) .handle {
    inline-size: 28px;
    block-size: 28px;
    translate: -2px -50%;
  }
  .control:active[aria-checked="true"] .handle {
    inline-size: 28px;
    block-size: 28px;
    translate: 14px -50%;
  }
  .control:disabled { cursor: default; pointer-events: none; opacity: ${e.state.disabledContent}; }
  :host([disabled]) label { cursor: default; pointer-events: none; }
`;_s("ui-switch",{formAssociated:!0,props:{checked:!1,disabled:!1,label:"",name:"",value:"on",icons:!1},styles:[z,Xs],setup({checked:t,disabled:o,label:n,name:i,value:a,icons:r},s){return ze(s,{name:i,value:a,checked:t,disabled:o}),Xo`
      <label>
        <button part="control" class=${()=>`control${r()?" with-icons":""}`} type="button" role="switch"
                aria-checked=${()=>String(t())}
                aria-labelledby=${()=>n()?"label":null}
                ?disabled=${o}
                @click=${()=>{o()||(t.set(!t()),s.emit("change",{checked:t()}))}}>
          <span part="handle" class="handle" aria-hidden="true">
            ${()=>r()?Xo`<ui-icon name=${()=>t()?"check":"close"}></ui-icon>`:null}
          </span>
        </button>
        ${()=>n()?Xo`<span id="label" part="label">${n}</span>`:Xo`<slot></slot>`}
      </label>`}});import{define as Ys,html as Yo,css as Gs,vars as Js,computed as ao,signal as In,effect as ir}from"../core/alacris.js";var $e=Js("ui-slider",{trackHeight:"4px",thumbSize:"20px",track:e.color.surfaceContainerHighest,active:e.color.primary,thumb:e.color.primary,bubbleBg:e.color.primary,bubbleFg:e.color.onPrimary}),Qs=Gs`
  :host { display: block; inline-size: 240px; }
  /* The native range input runs from the inline start; paint from there. */
  :host(:dir(rtl)) { --_ui-slider-to: left; }
  .root { position: relative; display: flex; align-items: center; }
  input {
    appearance: none;
    -webkit-appearance: none;
    inline-size: 100%;
    /* density never shrinks the touch target below 44px */
    block-size: max(44px, calc(48px + var(--ui-density, 0) * 4px));
    margin: 0;
    padding: 0;
    background: transparent;
    cursor: pointer;
  }
  /* The thumb halo below replaces the native outline as the focus indicator. */
  input:focus-visible { outline: none; }

  input::-webkit-slider-runnable-track {
    block-size: ${$e.trackHeight};
    border-radius: ${e.radius.full};
    background: linear-gradient(to var(--_ui-slider-to, right),
      ${$e.track} 0%,
      ${$e.track} var(--ui-slider-start, 0%),
      ${$e.active} var(--ui-slider-start, 0%),
      ${$e.active} var(--ui-slider-end, var(--ui-slider-fill, 0%)),
      ${$e.track} var(--ui-slider-end, var(--ui-slider-fill, 0%)),
      ${$e.track} 100%);
  }
  input::-webkit-slider-thumb {
    appearance: none;
    -webkit-appearance: none;
    inline-size: ${$e.thumbSize};
    block-size: ${$e.thumbSize};
    margin-block-start: calc((${$e.trackHeight} - ${$e.thumbSize}) / 2);
    border: none;
    border-radius: ${e.radius.full};
    background: ${$e.thumb};
    transition: box-shadow ${e.duration.short2} ${e.easing.standard};
  }
  input:hover::-webkit-slider-thumb {
    box-shadow: 0 0 0 10px color-mix(in srgb, ${$e.thumb} calc(${e.state.hover} * 100%), transparent);
  }
  input:focus-visible::-webkit-slider-thumb,
  input:active::-webkit-slider-thumb {
    box-shadow: 0 0 0 10px color-mix(in srgb, ${$e.thumb} calc(${e.state.focus} * 100%), transparent);
  }

  input::-moz-range-track {
    block-size: ${$e.trackHeight};
    border-radius: ${e.radius.full};
    background: ${$e.track};
  }
  input::-moz-range-progress {
    block-size: ${$e.trackHeight};
    border-radius: ${e.radius.full};
    background: ${$e.active};
  }
  input::-moz-range-thumb {
    inline-size: ${$e.thumbSize};
    block-size: ${$e.thumbSize};
    border: none;
    border-radius: ${e.radius.full};
    background: ${$e.thumb};
    transition: box-shadow ${e.duration.short2} ${e.easing.standard};
  }
  input:hover::-moz-range-thumb {
    box-shadow: 0 0 0 10px color-mix(in srgb, ${$e.thumb} calc(${e.state.hover} * 100%), transparent);
  }
  input:focus-visible::-moz-range-thumb {
    box-shadow: 0 0 0 10px color-mix(in srgb, ${$e.thumb} calc(${e.state.focus} * 100%), transparent);
  }

  input:disabled { cursor: default; pointer-events: none; opacity: ${e.state.disabledContent}; }

  .dual {
    position: relative;
    inline-size: 100%;
    /* Abs-pos thumbs are out of flow; without this the track collapses to 0. */
    block-size: max(44px, calc(48px + var(--ui-density, 0) * 4px));
  }
  .dual input { position: absolute; inset: 0; pointer-events: none; }
  .dual input::-webkit-slider-thumb { pointer-events: auto; }
  .dual input::-moz-range-thumb { pointer-events: auto; }
  .dual input:last-child::-webkit-slider-runnable-track { background: transparent; }
  .dual input:last-child::-moz-range-track { background: transparent; }
  .dual input:last-child::-moz-range-progress { background: transparent; }

  .bubble {
    position: absolute;
    inset-inline-start: var(--ui-slider-fill, 0%);
    inset-block-start: 0;
    translate: -50% -100%;
    padding: ${e.space(1)} ${e.space(2)};
    border-radius: ${e.radius.full};
    background: ${$e.bubbleBg};
    color: ${$e.bubbleFg};
    font: ${e.type.labelMd};
    letter-spacing: ${e.tracking.labelMd};
    white-space: nowrap;
    pointer-events: none;
  }
  /* inset-inline-start is right in RTL: centre on the thumb from that side. */
  :host(:dir(rtl)) .bubble { translate: 50% -100%; }
`;Ys("ui-slider",{formAssociated:!0,props:{value:0,min:0,max:100,step:1,range:!1,valueStart:0,valueEnd:100,label:"",disabled:!1,showValue:!1,name:""},styles:[z,Qs],setup({value:t,min:o,max:n,step:i,range:a,valueStart:r,valueEnd:s,label:l,disabled:d,showValue:c,name:p},m){let g=In(String(t.peek()));ir(()=>{g.set(a()?`${r()},${s()}`:String(t()))}),ze(m,{name:p,value:g,disabled:d});let f=H=>{let j=typeof H=="number"?H:parseFloat(H);return Number.isFinite(j)?j:o()};Object.defineProperty(m,"value",{configurable:!0,enumerable:!0,get(){return String(t())},set(H){t.set(f(H))}}),ir(()=>{m.setAttribute("value",String(t()))});let u=In(!1),C=In("end"),h=H=>{let j=o(),K=n()-j||1;return Math.min(100,Math.max(0,(H-j)/K*100))},D=ao(()=>h(t())),B=ao(()=>a()?h(r()):0),L=ao(()=>a()?h(s()):D()),V=ao(()=>a()?C()==="start"?B():L():D()),$=ao(()=>a()?C()==="start"?r():s():t()),A=H=>{let j=Number(H.value);return Number.isNaN(j)?o():j},v=H=>{m.emit(H,a()?{start:r(),end:s(),value:`${r()},${s()}`}:{value:t()})},S=H=>{H.stopPropagation(),t.set(A(H.target)),v("input")},y=H=>{H.stopPropagation(),t.set(A(H.target)),v("change")},P=H=>{H.stopPropagation(),r.set(Math.min(A(H.target),s())),C.set("start"),v("input")},q=H=>{H.stopPropagation(),s.set(Math.max(A(H.target),r())),C.set("end"),v("input")},w=H=>{H.stopPropagation(),r.set(Math.min(A(H.target),s())),v("change")},N=H=>{H.stopPropagation(),s.set(Math.max(A(H.target),r())),v("change")},_=ao(()=>({"--ui-slider-fill":D()+"%","--ui-slider-start":B()+"%","--ui-slider-end":L()+"%"}));return Yo`
      <div class="root" style=${_}>
        ${()=>a()?Yo`<div class="dual">
              <input part="input" type="range"
                     min=${o} max=${n} step=${i}
                     value=${r} .value=${r}
                     ?disabled=${d}
                     aria-label=${()=>l()?l()+" start":"Start"}
                     @input=${P} @change=${w}
                     @pointerdown=${()=>{u.set(!0),C.set("start")}}
                     @focus=${()=>{u.set(!0),C.set("start")}}
                     @blur=${()=>u.set(!1)}>
              <input part="input" type="range"
                     min=${o} max=${n} step=${i}
                     value=${s} .value=${s}
                     ?disabled=${d}
                     aria-label=${()=>l()?l()+" end":"End"}
                     @input=${q} @change=${N}
                     @pointerdown=${()=>{u.set(!0),C.set("end")}}
                     @focus=${()=>{u.set(!0),C.set("end")}}
                     @blur=${()=>u.set(!1)}>
            </div>`:Yo`<input part="input" type="range"
                     min=${o} max=${n} step=${i}
                     value=${t} .value=${t}
                     ?disabled=${d}
                     aria-label=${()=>l()||"Slider"}
                     @input=${S} @change=${y}
                     @pointerdown=${()=>u.set(!0)}
                     @focus=${()=>u.set(!0)}
                     @blur=${()=>u.set(!1)}>`}
        ${ee(()=>c()&&u(),()=>Yo`
            <output class="bubble" style=${()=>({insetInlineStart:V()+"%"})}
                    aria-hidden="true">${$}</output>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2"})}
      </div>`}});import{define as Zs,html as rr,css as el,vars as tl,computed as ar,signal as ol}from"../core/alacris.js";var On=tl("ui-rating",{activeFg:e.color.primary,emptyFg:e.color.onSurfaceVariant,gap:"2px"}),nl=el`
  :host { display: inline-flex; vertical-align: middle; }
  .root {
    display: inline-flex;
    align-items: center;
    gap: ${On.gap};
    border-radius: ${e.radius.sm};
    color: ${On.emptyFg};
    cursor: pointer;
  }
  ${X(".root")}
  .root.readonly, .root.disabled { cursor: default; }
  .root.disabled { pointer-events: none; }
  .star {
    display: inline-flex;
    transition: color ${e.duration.short2} ${e.easing.standard},
                scale ${e.duration.short2} ${e.easing.standard};
  }
  .star.filled { color: ${On.activeFg}; }
  .root:not(.readonly):not(.disabled) .star:hover { scale: 1.15; }
  .root.disabled .star,
  .root.disabled .star.filled {
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;Zs("ui-rating",{props:{value:0,max:5,readonly:!1,disabled:!1,label:"Rating",size:""},styles:[z,nl],setup({value:t,max:o,readonly:n,disabled:i,label:a,size:r},s){let l=ol(0),d=ar(()=>l()>0?l():t()),c=()=>!n()&&!i(),p=u=>{u!==t()&&(t.set(u),s.emit("change",{value:u}))},m=u=>{c()&&(l.set(0),p(u===t()?0:u))},g=u=>{if(!c())return;let C;switch(je(s)&&{ArrowLeft:"ArrowRight",ArrowRight:"ArrowLeft"}[u.key]||u.key){case"ArrowRight":case"ArrowUp":C=Math.min(o(),t()+1);break;case"ArrowLeft":case"ArrowDown":C=Math.max(0,t()-1);break;case"Home":C=0;break;case"End":C=o();break;default:return}u.preventDefault(),p(C)},f=ar(()=>["root",n()&&"readonly",i()&&"disabled"].filter(Boolean).join(" "));return rr`
      <div part="root" class=${f} role="slider"
           tabindex=${()=>i()?null:"0"}
           aria-label=${a}
           aria-valuemin="0" aria-valuemax=${o} aria-valuenow=${t}
           aria-valuetext=${()=>`${t()} of ${o()} stars`}
           aria-readonly=${()=>n()?"true":null}
           aria-disabled=${()=>i()?"true":null}
           style=${()=>r()?{"--ui-icon-size":r()}:null}
           @keydown=${g}
           @pointerleave=${()=>l.set(0)}>
        ${()=>{let u=d(),C=Math.max(0,o()),h=[];for(let D=1;D<=C;D++)h.push(rr`
              <span class="star ${u>=D?"filled":""}" aria-hidden="true"
                    @click=${()=>m(D)}
                    @pointerenter=${()=>c()&&l.set(D)}>
                <ui-icon name=${u>=D?"star":"star-border"}></ui-icon>
              </span>`);return h}}
      </div>`}});import{define as il,html as mt,css as rl,vars as al,computed as Go,signal as sr}from"../core/alacris.js";var xe=al("ui-text-field",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,errorFg:e.color.error,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",stepperWidth:"18px"}),sl=rl`
  :host { display: block; inline-size: 240px; }
  .root { display: block; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    min-block-size: calc(${xe.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)};
    border-radius: ${xe.radius};
    font: ${xe.font};
    color: ${xe.fg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  /* Resize lives on .grow, not the textarea, so padding on the text
     does not inset the native grip from the field's corner. */
  .multiline .field {
    padding-inline: 0;
    align-items: stretch;
  }
  .grow {
    flex: 1;
    min-inline-size: 0;
    display: flex;
    align-self: stretch;
  }
  .multiline .grow {
    resize: vertical;
    overflow: hidden;
    min-block-size: calc(${xe.height} + var(--ui-density, 0) * 4px);
  }
  .disabled .grow { resize: none; }
  .filled .field {
    background: ${xe.bg};
    border-start-start-radius: ${xe.radius};
    border-start-end-radius: ${xe.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled.focused .field::after { block-size: 2px; background: ${xe.accent}; }
  .filled.error .field::after { background: ${xe.errorFg}; }
  /* Opaque band so scrolled lines do not paint over the floating label. */
  .filled.multiline.floating.has-label .field::before {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-start: 0;
    block-size: 24px;
    background: ${xe.bg};
    pointer-events: none;
    z-index: 1;
    border-start-start-radius: inherit;
    border-start-end-radius: inherit;
  }

  /* Outlined: a fieldset draws the border; its legend opens the label notch. */
  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${xe.outlineColor};
    border-radius: ${xe.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: inherit;
    font-size: 0.75rem;
    letter-spacing: inherit;
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: 4px 5px;
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined.focused fieldset { border-width: 2px; border-color: ${xe.accent}; }
  .outlined.error fieldset { border-color: ${xe.errorFg}; }
  .root:hover:not(.focused):not(.error) fieldset { border-color: ${e.color.onSurface}; }
  .filled .filled-hover {
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(.focused):not(.error):not(.disabled) .filled-hover {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(.focused):not(.error):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: 50%;
    translate: 0 -50%;
    color: ${xe.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    z-index: 2;
    transition: inset-block-start ${e.duration.short3} ${e.easing.standard},
                inset-inline-start ${e.duration.short3} ${e.easing.standard},
                translate ${e.duration.short3} ${e.easing.standard},
                font-size ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  .with-leading .label { inset-inline-start: calc(${e.space(4)} + 1.5rem + ${e.space(2)}); }
  /* Multi-line fields anchor the unfloated label centered on the first text line. */
  .multiline:not(.floating) .label { inset-block-start: 28px; }
  .filled.floating .label { translate: 0 calc(-50% - 16px); font-size: 0.75rem; }
  .filled.multiline.floating .label { inset-block-start: 16px; translate: 0 -50%; font-size: 0.75rem; }
  .outlined.floating .label {
    inset-inline-start: ${e.space(4)};
    inset-block-start: 0;
    translate: 0 -50%;
    font-size: 0.75rem;
  }
  .focused .label { color: ${xe.accent}; }
  .error .label { color: ${xe.errorFg}; }

  input, textarea {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  .filled.has-label input { padding-block-start: 18px; }
  textarea {
    display: block;
    flex: 1;
    inline-size: 100%;
    min-block-size: 0;
    resize: none;
    padding: ${e.space(4)};
  }
  .filled.has-label textarea { padding-top: ${e.space(7)}; }
  .with-leading.multiline .field { padding-inline-start: ${e.space(4)}; }
  .with-leading.multiline textarea { padding-inline-start: 0; }
  /* A number field's spin buttons are laid out at the inline end of the
     input's *content* box rather than at the edge of the field. That is the
     opposite of what it looks like, and it is why the obvious fix makes
     things worse: padding the input to reserve a lane for them moves the end
     of the content box inward and takes the buttons with it, so they land
     further onto the label than they started. That is what shipped in 0.2.3
     — a chevron sitting on the "n" of "Min", clipped to a single arrow —
     and it was a regression, not the original complaint.

     They cannot be moved out of the way either: margin-inline-end on the
     pseudo-element is ignored. So they are left where the browser puts them,
     at the end of the field where there is already room, and only the label
     and the legend are shortened, so a long one ellipsises before it reaches
     the buttons rather than sliding underneath them. appearance:none does
     not help here: it removes the field's own chrome and leaves the
     ::-webkit-*-spin-button alone, which is why this needs saying. */
  .numeric .label {
    max-inline-size: calc(100% - ${e.space(4)} - ${xe.stepperWidth});
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .numeric legend { max-inline-size: calc(100% - ${xe.stepperWidth}); }
  .numeric input::-webkit-outer-spin-button,
  .numeric input::-webkit-inner-spin-button {
    /* Nudged off the text rather than sitting tight against it, and always
       visible: a stepper that only appears on hover is a control nobody
       knows is there. */
    margin: 0;
    margin-inline-start: ${e.space(2)};
    opacity: 1;
  }
  /* Firefox draws no buttons at all unless asked. Asking for them makes the
     two engines agree about what a number field looks like. */
  @supports (-moz-appearance: number-input) {
    .numeric input { -moz-appearance: number-input; }
  }

  input::placeholder, textarea::placeholder { color: ${xe.labelFg}; opacity: 0; transition: opacity ${e.duration.short2} linear; }
  .floating input::placeholder, .floating textarea::placeholder { opacity: 1; }

  .below {
    display: flex;
    justify-content: space-between;
    gap: ${e.space(4)};
    padding-inline: ${e.space(4)};
    padding-block-start: ${e.space(1)};
    font: ${e.type.bodySm};
    letter-spacing: ${e.tracking.bodySm};
    color: ${xe.labelFg};
  }
  .error .below .msg { color: ${xe.errorFg}; }
  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
  ::slotted([slot]) { color: ${xe.labelFg}; }
`;il("ui-text-field",{formAssociated:!0,props:{variant:"filled",label:"",value:"",type:"text",placeholder:"",helper:"",error:"",disabled:!1,required:!1,clearable:!1,name:"",maxlength:0,rows:3,autocomplete:"",autocapitalize:"",autocorrect:"",spellcheck:"",inputmode:"",enterkeyhint:""},styles:[z,sl],setup(t,o){let{variant:n,label:i,value:a,type:r,placeholder:s,helper:l,error:d,disabled:c,required:p,clearable:m,name:g,maxlength:f,rows:u,autocomplete:C,autocapitalize:h,autocorrect:D,spellcheck:B,inputmode:L,enterkeyhint:V}=t,$=F=>()=>F()===""?null:F();ze(o,{name:g,value:a,disabled:c});let A=sr(!1),v=sr(!1),S;o.focus=F=>S?.focus(F);let y=Go(()=>A()||a()!==""||s()!==""),P=Go(()=>["root",n(),y()&&"floating",A()&&"focused",d()&&"error",c()&&"disabled",i()&&"has-label",v()&&"with-leading",r()==="textarea"&&"multiline",r()==="number"&&"numeric"].filter(Boolean).join(" ")),q=!1,w=()=>{q=!0},N=F=>{q=!1,_(F)},_=F=>{F.type==="input"&&F.stopPropagation(),!q&&(a.set(F.target.value),o.emit("input",{value:a()}))},H=()=>o.emit("change",{value:a()}),j=()=>{a.set(""),o.emit("clear"),o.emit("input",{value:""}),S?.focus()},K=Go(()=>d()||l()||null),J=Go(()=>f()>0?`${a().length} / ${f()}`:null),Y=mt`
      <slot name="leading" ref=${F=>F.addEventListener("slotchange",()=>v.set(F.assignedElements().length>0))}></slot>
      ${()=>r()==="textarea"?mt`<span class="grow"><textarea part="input" ref=${F=>S=F}
              .value=${a} rows=${u}
              placeholder=${()=>s()||null}
              maxlength=${()=>f()>0?f():null}
              ?required=${p} ?disabled=${c}
              aria-invalid=${()=>d()?"true":null}
              autocomplete=${$(C)}
              autocapitalize=${$(h)}
              autocorrect=${$(D)}
              spellcheck=${$(B)}
              inputmode=${$(L)}
              enterkeyhint=${$(V)}
              @compositionstart=${w}
              @compositionend=${N}
              @input=${_} @change=${H}
              @focus=${()=>A.set(!0)} @blur=${()=>A.set(!1)}></textarea></span>`:mt`<input part="input" ref=${F=>S=F}
              type=${r} .value=${a}
              placeholder=${()=>s()||null}
              maxlength=${()=>f()>0?f():null}
              ?required=${p} ?disabled=${c}
              aria-invalid=${()=>d()?"true":null}
              autocomplete=${$(C)}
              autocapitalize=${$(h)}
              autocorrect=${$(D)}
              spellcheck=${$(B)}
              inputmode=${$(L)}
              enterkeyhint=${$(V)}
              @compositionstart=${w}
              @compositionend=${N}
              @input=${_} @change=${H}
              @focus=${()=>A.set(!0)} @blur=${()=>A.set(!1)}>`}
      ${()=>m()&&a()!==""&&!c()?mt`<ui-icon-button icon="close" label="Clear" @click=${j}></ui-icon-button>`:mt`<slot name="trailing"></slot>`}`;return mt`
      <label class=${P}>
        <span class="field" part="field">
          ${()=>n()==="filled"?mt`<span class="filled-hover" aria-hidden="true"></span>`:null}
          ${()=>n()==="outlined"?mt`<fieldset aria-hidden="true"><legend><span>${i}${()=>p()?" *":""}</span></legend></fieldset>`:null}
          ${()=>i()?mt`<span class="label" part="label">${i}${()=>p()?" *":""}</span>`:null}
          ${Y}
        </span>
        ${()=>K()||J()?mt`<span class="below" part="helper">
              <span class="msg" role=${()=>d()?"alert":null}>${K}</span>
              ${()=>J()&&mt`<span class="count">${J}</span>`}
            </span>`:null}
      </label>`}});import{define as ml,html as so,css as gl,vars as bl,computed as Ot,signal as Jo,effect as Xt,onCleanup as lr}from"../core/alacris.js";import{define as ll,html as cl,css as dl,vars as pl,effect as qn}from"../core/alacris.js";var Lo=pl("ui-option",{fg:e.color.onSurface,selectedBg:e.color.secondaryContainer,selectedFg:e.color.onSecondaryContainer,font:e.type.bodyLg,height:"48px"}),ul=0,fl=dl`
  :host { display: block; cursor: pointer; user-select: none; }
  /* A select that filters its options marks the ones that do not match. The
     option hides itself rather than being hidden by a ::slotted() rule in the
     select's shadow tree, which the option's own :host display would win
     against. */
  :host([data-ui-filtered]) { display: none; }
  .control {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    gap: ${e.space(3)};
    min-block-size: calc(${Lo.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)};
    font: ${Lo.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${Lo.fg};
  }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  :host(:hover) .layer { opacity: ${e.state.hover}; }
  :host([data-active]) .layer { opacity: ${e.state.focus}; }
  :host(:active) .layer { opacity: ${e.state.pressed}; }
  :host([aria-selected="true"]) .control {
    background: ${Lo.selectedBg};
    color: ${Lo.selectedFg};
  }
  :host([aria-disabled="true"]) { pointer-events: none; cursor: default; }
  :host([aria-disabled="true"]) .control {
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;ll("ui-option",{props:{value:"",disabled:!1,selected:!1,active:!1},styles:[z,fl],setup({disabled:t,selected:o,active:n},i){return i.id||(i.id=`ui-option-${++ul}`),i.setAttribute("role","option"),qn(()=>i.setAttribute("aria-selected",String(o()))),qn(()=>{t()?i.setAttribute("aria-disabled","true"):i.removeAttribute("aria-disabled")}),qn(()=>i.toggleAttribute("data-active",n())),cl`
      <div class="control" part="control" ref=${a=>G(a,{disabled:t})}>
        <span class="layer" aria-hidden="true"></span>
        <slot></slot>
      </div>`}});var ke=bl("ui-select",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",panelBg:e.color.surfaceContainer}),hl=gl`
  :host { display: block; inline-size: 240px; }
  .root { display: block; position: relative; }
  .field-wrap { position: relative; display: block; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    inline-size: 100%;
    min-block-size: calc(${ke.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)};
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    border-radius: ${ke.radius};
    background: transparent;
    font: ${ke.font};
    letter-spacing: ${e.tracking.bodyLg};
    text-align: start;
    color: ${ke.fg};
    cursor: pointer;
    --ui-icon-size: 1.5rem;
  }
  .filled .field {
    background: ${ke.bg};
    border-start-start-radius: ${ke.radius};
    border-start-end-radius: ${ke.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled:focus-within .field::after,
  .filled.open .field::after { block-size: 2px; background: ${ke.accent}; }
  .filled .field::before {
    content: '';
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::before {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  /* Outlined: a fieldset (sibling of the button — never inside it, or the
     UA paints a second inner border) draws the notchable outline. */
  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${ke.outlineColor};
    border-radius: ${ke.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: inherit;
    font-size: 0.75rem;
    letter-spacing: inherit;
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: 4px 5px;
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined:focus-within fieldset,
  .outlined.open fieldset { border-width: 2px; border-color: ${ke.accent}; }
  .root:hover:not(:focus-within):not(.open) fieldset { border-color: ${e.color.onSurface}; }

  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: 50%;
    translate: 0 -50%;
    color: ${ke.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    transition: inset-block-start ${e.duration.short3} ${e.easing.standard},
                inset-inline-start ${e.duration.short3} ${e.easing.standard},
                translate ${e.duration.short3} ${e.easing.standard},
                font-size ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  .filled.floating .label { translate: 0 calc(-50% - 16px); font-size: 0.75rem; }
  .outlined.floating .label {
    inset-block-start: 0;
    translate: 0 -50%;
    font-size: 0.75rem;
  }
  .open .label, :focus-within .label { color: ${ke.accent}; }

  .value {
    flex: 1;
    min-inline-size: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    min-block-size: 1lh;
  }
  .filled.has-label .value { padding-block-start: 18px; }
  .value.empty { color: ${ke.labelFg}; }

  .arrow {
    color: ${ke.labelFg};
    transition: rotate ${e.duration.short3} ${e.easing.standard};
  }
  .open .arrow { rotate: 180deg; }

  .panel {
    position: fixed;
    z-index: ${e.z.popup};
    min-inline-size: 112px;
    max-inline-size: calc(100vw - 16px);
    max-block-size: 40vh;
    max-block-size: 40dvh;
    /* The filter field stays put while the options scroll under it, so the
       panel is a column and the list is what overflows. Without this the box
       you are typing into scrolls off the top of the list it is filtering. */
    display: flex;
    flex-direction: column;
    overflow: hidden;
    background: ${ke.panelBg};
    border-radius: ${e.radius.xs};
    box-shadow: ${e.elevation[2]};
    transform-origin: top center;
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] { margin: 0; inset: auto; border: none; padding: 0; color: ${ke.fg}; }
  .options { overflow: auto; padding-block: ${e.space(2)}; }

  .search {
    flex: none;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    padding: ${e.space(2)} ${e.space(3)};
    border-block-end: 1px solid ${ke.outlineColor};
    color: ${ke.labelFg};
  }
  .search input {
    /* A flex item will not shrink below its content, and a text input's
       intrinsic width is wider than a narrow select. */
    min-inline-size: 0;
    flex: 1 1 auto;
    background: transparent;
    border: 0;
    outline: none;
    color: ${ke.fg};
    font: ${ke.font};
    padding: 0;
  }
  .search input::placeholder { color: ${ke.labelFg}; }
  .empty {
    padding: ${e.space(3)};
    color: ${ke.labelFg};
    font: ${ke.font};
  }

  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
`;ml("ui-select",{formAssociated:!0,props:{label:"",value:"",variant:"filled",disabled:!1,required:!1,name:"",placeholder:"",search:"auto",searchThreshold:8,searchPlaceholder:"Search"},styles:[z,hl],setup(t,o){let{label:n,value:i,variant:a,disabled:r,required:s,name:l,placeholder:d,search:c,searchThreshold:p,searchPlaceholder:m}=t;ze(o,{name:l,value:i,disabled:r});let g=Jo(!1),f=Jo(-1),u=null,C=null,h=null,D=Jo(0),B=typeof MutationObserver=="function"?MutationObserver:typeof window<"u"?window.MutationObserver:null;if(B){let E=new B(()=>D.update(W=>W+1));E.observe(o,{childList:!0,subtree:!0,characterData:!0}),lr(()=>E.disconnect())}queueMicrotask(()=>D.update(E=>E+1));let L=Ot(()=>(D(),[...o.querySelectorAll("ui-option")])),V=E=>{let W=E.value;return W==null||W===""?E.getAttribute("value")||"":String(W)},$=E=>!!E.disabled||E.hasAttribute("disabled"),A=E=>(E.textContent||"").trim(),v=Jo(""),S=E=>String(E).toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g,""),y=Ot(()=>{let E=String(c()||"auto");return E==="never"||E==="false"?!1:E==="always"||E==="true"?!0:L().length>=Number(p()||8)}),P=Ot(()=>L().map(E=>{let W=A(E);return{el:E,label:W,folded:S(W)}})),q=Ot(()=>{let E=L(),W=S(v()).trim();return!W||!y()?E:P().filter(Q=>Q.folded.includes(W)).map(Q=>Q.el)});Xt(()=>{let E=L(),W=q();if(W===E){for(let de of E)de.hasAttribute("data-ui-filtered")&&de.removeAttribute("data-ui-filtered");return}let Q=new Set(W);for(let de of E){let pe=!Q.has(de);de.hasAttribute("data-ui-filtered")!==pe&&de.toggleAttribute("data-ui-filtered",pe)}}),Xt(()=>{let E=q();if(!g())return;let W=E[f()];(!W||$(W))&&f.set(E.findIndex(Q=>!$(Q)))});let w=Ot(()=>{let E=L().find(W=>V(W)===i());return E?A(E):i()}),N=Ot(()=>w()!==""||d()!==""||g()),_=Ot(()=>["root",a(),N()&&"floating",g()&&"open",r()&&"disabled",n()&&"has-label"].filter(Boolean).join(" "));Xt(()=>{let E=L(),W=i();for(let Q of E){let de=V(Q)===W;Q.hasAttribute("selected")!==de&&Q.toggleAttribute("selected",de)}});let H=null;Xt(()=>{let E=g()?q()[f()]??null:null;H&&H!==E&&H.hasAttribute("active")&&H.removeAttribute("active"),E&&!E.hasAttribute("active")&&E.setAttribute("active",""),H=E});let j=Ot(()=>g()?q()[f()]?.id??null:null),K=()=>{if(r()||g())return;let E=q(),W=E.findIndex(Q=>V(Q)===i()&&!$(Q));W<0&&(W=E.findIndex(Q=>!$(Q))),f.set(W),g.set(!0)},J=()=>{g.set(!1),v.set("")},Y=E=>{if(!E||$(E))return;let W=V(E);i.set(W),o.emit("change",{value:W}),J(),u?.focus()};Xt(()=>{if(g())return Tt(()=>{J(),u?.focus()})}),Xt(()=>{if(!g())return;let E=W=>{W.composedPath().includes(o)||J()};return document.addEventListener("pointerdown",E),()=>document.removeEventListener("pointerdown",E)}),Xt(()=>{!g()&&h&&(h(),h=null)}),lr(()=>h?.()),o.addEventListener("click",E=>{let W=E.target instanceof Element&&E.target.closest("ui-option");W&&g()&&Y(W)});let F=E=>{let W=q();if(!W.length)return;let Q=f();for(let de=0;de<W.length;de++)if(Q=Q<0?E>0?0:W.length-1:(Q+E+W.length)%W.length,!$(W[Q])){f.set(Q);return}},se=E=>{let W=q(),Q=E.toLowerCase(),de=f()+1;for(let pe=0;pe<W.length;pe++){let Ee=(de+pe)%W.length;if(!$(W[Ee])&&A(W[Ee]).toLowerCase().startsWith(Q)){f.set(Ee);return}}},be=E=>{if(r())return;let W=q();if(!g()){if(E.key==="Enter"||E.key===" "||E.key==="ArrowDown"||E.key==="ArrowUp")E.preventDefault(),K();else if(E.key.length===1&&E.key!==" "){se(E.key);let Q=W[f()];Q&&(i.set(V(Q)),o.emit("change",{value:i()}))}return}switch(E.key){case"ArrowDown":E.preventDefault(),F(1);break;case"ArrowUp":E.preventDefault(),F(-1);break;case"Home":E.preventDefault(),f.set(W.findIndex(Q=>!$(Q)));break;case"End":{E.preventDefault();for(let Q=W.length-1;Q>=0;Q--)if(!$(W[Q])){f.set(Q);break}break}case"Enter":case" ":E.preventDefault(),Y(W[f()]);break;case"Tab":J();break;default:E.key.length===1&&E.key!==" "&&se(E.key)}},Me=E=>Re(E,u,{placement:"bottom-start",matchWidth:!0,steadyWidth:!0,offset:4}),Ae=E=>{h?.(),h=Me(E),queueMicrotask(()=>{if(!(!E.isConnected||!g.peek())){try{E.showPopover?.()}catch{E.removeAttribute("popover")}h?.(),h=Me(E)}})},Ve=E=>{if(g())switch(E.key){case"ArrowDown":E.preventDefault(),E.stopPropagation(),F(1);break;case"ArrowUp":E.preventDefault(),E.stopPropagation(),F(-1);break;case"Enter":E.preventDefault(),E.stopPropagation(),Y(q()[f()]);break;case"Tab":J();break;default:}},Ce=E=>{C=E,E&&queueMicrotask(()=>E.focus())},he=()=>so`
      <div class="search">
        <ui-icon name="search"></ui-icon>
        <input type="text" part="search" autocomplete="off" spellcheck="false"
               role="combobox" aria-expanded="true" aria-controls="listbox"
               aria-autocomplete="list" aria-activedescendant=${j}
               aria-label=${()=>m()||"Search"}
               placeholder=${()=>m()||"Search"}
               .value=${v}
               @input=${E=>v.set(E.composedPath()[0].value)}
               @keydown=${Ve}
               ref=${Ce}></div>`;return so`
      <div class=${_}>
        <div class="field-wrap">
          ${()=>a()==="outlined"?so`<fieldset aria-hidden="true"><legend><span>${n}${()=>s()?" *":""}</span></legend></fieldset>`:null}
          <button type="button" class="field" part="control" role="combobox"
                  aria-haspopup="listbox" aria-controls="listbox"
                  aria-expanded=${()=>String(g())}
                  aria-required=${()=>s()?"true":null}
                  aria-activedescendant=${j}
                  aria-label=${()=>n()||d()||null}
                  ?disabled=${r}
                  @click=${()=>g()?J():K()}
                  @keydown=${be}
                  ref=${E=>u=E}>
            ${()=>n()?so`<span class="label" part="label">${n}${()=>s()?" *":""}</span>`:null}
            <span class=${()=>`value${w()?"":" empty"}`}>${()=>w()||d()}</span>
            <ui-icon class="arrow" name="arrow-drop-down"></ui-icon>
          </button>
        </div>
        ${ee(g,()=>so`
      <div class="panel" part="panel" popover="manual" ref=${Ae}>
        ${()=>y()?he():null}
        <div class="options" role="listbox" id="listbox" aria-label=${()=>n()||null}>
          <slot></slot>
        </div>
        ${()=>q().length?null:so`<div class="empty">No matches</div>`}
      </div>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2",enterEasing:"emphasizedDecelerate",exitEasing:"emphasizedAccelerate",onEntered:()=>o.emit("open",null,Se),onExited:()=>o.emit("close",null,Se)})}
      </div>`}});import{define as $l,html as Vo,css as vl,vars as yl,computed as lo,signal as Qo,effect as Zo,onCleanup as xl,each as kl}from"../core/alacris.js";var Be=yl("ui-autocomplete",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",panelBg:e.color.surfaceContainer}),wl=vl`
  :host { display: block; inline-size: 240px; }
  .root { display: block; position: relative; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    min-block-size: calc(${Be.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)};
    border-radius: ${Be.radius};
    font: ${Be.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${Be.fg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  .filled .field {
    background: ${Be.bg};
    border-start-start-radius: ${Be.radius};
    border-start-end-radius: ${Be.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled.focused .field::after { block-size: 2px; background: ${Be.accent}; }
  .filled .field::before {
    content: '';
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(.focused):not(.disabled) .field::before {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(.focused):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${Be.outlineColor};
    border-radius: ${Be.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: inherit;
    font-size: 0.75rem;
    letter-spacing: inherit;
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: 4px 5px;
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined.focused fieldset { border-width: 2px; border-color: ${Be.accent}; }
  .root:hover:not(.focused) fieldset { border-color: ${e.color.onSurface}; }

  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: 50%;
    translate: 0 -50%;
    color: ${Be.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    transition: inset-block-start ${e.duration.short3} ${e.easing.standard},
                inset-inline-start ${e.duration.short3} ${e.easing.standard},
                translate ${e.duration.short3} ${e.easing.standard},
                font-size ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  .filled.floating .label { translate: 0 calc(-50% - 16px); font-size: 0.75rem; }
  .outlined.floating .label {
    inset-block-start: 0;
    translate: 0 -50%;
    font-size: 0.75rem;
  }
  .focused .label { color: ${Be.accent}; }

  input {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  .filled.has-label input { padding-block-start: 18px; }
  input::placeholder { color: ${Be.labelFg}; opacity: 0; transition: opacity ${e.duration.short2} linear; }
  .floating input::placeholder { opacity: 1; }

  .arrow {
    color: ${Be.labelFg};
    transition: rotate ${e.duration.short3} ${e.easing.standard};
  }
  .expanded .arrow { rotate: 180deg; }

  .panel {
    position: fixed;
    z-index: ${e.z.popup};
    min-inline-size: 112px;
    max-inline-size: calc(100vw - 16px);
    max-block-size: 40vh;
    max-block-size: 40dvh;
    overflow: auto;
    padding-block: ${e.space(2)};
    background: ${Be.panelBg};
    border-radius: ${e.radius.xs};
    box-shadow: ${e.elevation[2]};
    transform-origin: top center;
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] { margin: 0; inset: auto; border: none; padding-inline: 0; color: inherit; }
  .opt {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    min-block-size: calc(48px + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)};
    font: ${Be.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${Be.fg};
    cursor: pointer;
    user-select: none;
  }
  .opt .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .opt:hover .layer { opacity: ${e.state.hover}; }
  .opt.active .layer { opacity: ${e.state.focus}; }
  .opt:active .layer { opacity: ${e.state.pressed}; }
  .opt[aria-selected="true"] { background: ${e.color.secondaryContainer}; color: ${e.color.onSecondaryContainer}; }

  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
`;$l("ui-autocomplete",{formAssociated:!0,props:{label:"",value:"",options:[],variant:"filled",disabled:!1,required:!1,name:"",placeholder:"",freeSolo:!1},styles:[z,wl],setup(t,o){let{label:n,value:i,options:a,variant:r,disabled:s,required:l,name:d,placeholder:c,freeSolo:p}=t;ze(o,{name:d,value:i,disabled:s});let m=Qo(""),g=Qo(!1),f=Qo(!1),u=Qo(-1),C=null,h=null,D=lo(()=>(a()||[]).map(F=>typeof F=="string"?{value:F,label:F}:{value:String(F.value),label:F.label!=null?String(F.label):String(F.value)})),B=F=>D().find(se=>se.value===F)?.label??F;Zo(()=>m.set(B(i())));let L=lo(()=>{let F=m().trim().toLowerCase();return F?D().filter(se=>se.label.toLowerCase().includes(F)):D()});Zo(()=>{L(),u.set(-1)});let V=lo(()=>L()[u()]??null),$=lo(()=>f()&&!s()&&L().length>0),A=lo(()=>g()||m()!==""||c()!==""),v=lo(()=>["root",r(),A()&&"floating",g()&&"focused",$()&&"expanded",s()&&"disabled",n()&&"has-label"].filter(Boolean).join(" ")),S=F=>{let se=B(F);F!==i()&&(i.set(F),o.emit("change",{value:F})),m.set(se),f.set(!1)},y=!1,P=()=>{y=!0},q=F=>{y=!1,w(F)},w=F=>{F.stopPropagation(),!y&&(m.set(F.target.value),f.set(!0),o.emit("input",{value:F.target.value}))},N=F=>{let se=L();if(!se.length)return;let be=u();u.set(be<0?F>0?0:se.length-1:(be+F+se.length)%se.length)},_=F=>{switch(F.key){case"ArrowDown":F.preventDefault(),f()||f.set(!0),N(1);break;case"ArrowUp":F.preventDefault(),f()||f.set(!0),N(-1);break;case"Enter":$()&&V()?(F.preventDefault(),S(V().value)):p()&&S(m().trim());break}};Zo(()=>{if($())return Tt(()=>f.set(!1))});let H=()=>{g.set(!0),f.set(!0)},j=()=>{g.set(!1),f.set(!1);let F=m().trim();if(p()){S(F);return}let se=D().find(be=>be.label.toLowerCase()===F.toLowerCase());se?S(se.value):m.set(B(i()))};Zo(()=>{!$()&&h&&(h(),h=null)}),xl(()=>h?.());let K=F=>Re(F,C,{placement:"bottom-start",matchWidth:!0,steadyWidth:!0,offset:4}),J=F=>{h?.(),h=K(F),queueMicrotask(()=>{if(!(!F.isConnected||!$.peek())){try{F.showPopover?.()}catch{F.removeAttribute("popover")}h?.(),h=K(F)}})};return Vo`
      <div class=${v}>
        <label class="field" part="field" ref=${F=>C=F}>
          ${()=>r()==="outlined"?Vo`<fieldset aria-hidden="true"><legend><span>${n}${()=>l()?" *":""}</span></legend></fieldset>`:null}
          ${()=>n()?Vo`<span class="label" part="label">${n}${()=>l()?" *":""}</span>`:null}
          <input part="input" role="combobox" aria-autocomplete="list"
                 aria-haspopup="listbox" aria-controls="panel"
                 aria-expanded=${()=>String($())}
                 aria-activedescendant=${()=>$()&&V()?"ui-ac-active":null}
                 .value=${m}
                 placeholder=${()=>c()||null}
                 ?disabled=${s} ?required=${l}
                 @compositionstart=${P}
                 @compositionend=${q}
                 @input=${w} @change=${F=>F.stopPropagation()} @keydown=${_}
                 @focus=${H} @blur=${j}>
          <ui-icon class="arrow" name="arrow-drop-down"></ui-icon>
        </label>
        ${ee($,()=>Vo`
      <div class="panel" part="panel" popover="manual" role="listbox" id="panel"
           aria-label=${()=>n()||null} ref=${J}>
        ${kl(()=>L(),F=>Vo`
            <div role="option"
                 class=${()=>({opt:!0,active:V()?.value===F().value})}
                 id=${()=>V()?.value===F().value?"ui-ac-active":null}
                 aria-selected=${()=>String(i()===F().value)}
                 @pointerdown=${se=>se.preventDefault()}
                 @click=${()=>S(F().value)}>
              <span class="layer" aria-hidden="true"></span>
              ${()=>F().label}
            </div>`,F=>F.value)}
      </div>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2",enterEasing:"emphasizedDecelerate",exitEasing:"emphasizedAccelerate"})}
      </div>`}});import{define as zl,html as Eo,css as Sl,vars as Ml,computed as en,effect as cr}from"../core/alacris.js";var yt=Ml("ui-chip",{height:"32px",radius:e.radius.sm,fg:e.color.onSurfaceVariant,labelFg:e.color.onSurface,outlineColor:e.color.outlineVariant,selectedBg:e.color.secondaryContainer,selectedFg:e.color.onSecondaryContainer,font:e.type.labelLg}),Cl=Sl`
  :host {
    display: inline-flex;
    vertical-align: middle;
    border-radius: ${yt.radius};
    outline: none;
    --_dir: 1;
  }
  :host(:dir(rtl)) { --_dir: -1; }
  ${X(":host")}
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 0;
    block-size: calc(${yt.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(3)};
    border: 1px solid ${yt.outlineColor};
    border-radius: ${yt.radius};
    background: transparent;
    color: ${yt.fg};
    font: ${yt.font};
    letter-spacing: ${e.tracking.labelLg};
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    --ui-icon-size: 1.125rem;
    transition: background-color ${e.duration.short2} ${e.easing.standard},
                border-color ${e.duration.short2} ${e.easing.standard};
  }
  /* Reserve the check slot for filter chips so toggling selection never
     changes the chip's inline size or pushes sibling chips sideways. */
  .filter .control, .with-lead .control { padding-inline-start: ${e.space(2)}; }
  .lead {
    display: inline-grid;
    place-items: center;
    inline-size: 1.125rem;
    min-inline-size: 0;
    block-size: 1.125rem;
    margin-inline-end: ${e.space(2)};
    overflow: hidden;
    opacity: 0;
    pointer-events: none;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .lead.on {
    opacity: 1;
    pointer-events: auto;
  }
  .lead ui-icon {
    grid-area: 1 / 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
  }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  :host(:focus-visible) .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }

  .label {
    display: inline-flex;
    align-items: center;
    color: ${yt.labelFg};
  }
  /* While a filter chip without a custom icon is idle, centre its label across
     the reserved check slot using a compositor-only translate. */
  .filter:not(.checked):not(.with-lead) .label {
    translate: calc(var(--_dir, 1) * (1.125rem + ${e.space(1)}) / -2) 0;
  }
  .filter.with-dismiss:not(.checked):not(.with-lead) .label {
    translate: calc(var(--_dir, 1) * (1.125rem + ${e.space(2)}) / -2) 0;
  }
  @media (prefers-reduced-motion: no-preference) {
    .label {
      transition: translate ${e.duration.short4} ${e.easing.emphasized};
    }
  }
  .with-dismiss .control { padding-inline-end: ${e.space(2)}; }
  .selected .control, :host([aria-selected="true"]) .control {
    background: ${yt.selectedBg};
    border-color: transparent;
    color: ${yt.selectedFg};
  }
  .selected .label, :host([aria-selected="true"]) .label { color: ${yt.selectedFg}; }

  .dismiss {
    margin-inline-start: ${e.space(2)};
    --ui-icon-button-size: 18px;
    --ui-icon-size: 1.125rem;
  }

  :host([aria-disabled="true"]) { pointer-events: none; }
  :host([aria-disabled="true"]) .control {
    cursor: default;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    border-color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
  :host([aria-disabled="true"]) .label {
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;zl("ui-chip",{props:{variant:"assist",selected:!1,disabled:!1,icon:"",dismissible:!1,value:""},styles:[z,Cl],setup({variant:t,selected:o,disabled:n,icon:i,dismissible:a},r){cr(()=>{t()==="filter"?(r.setAttribute("role","option"),r.setAttribute("aria-selected",String(o()))):(r.setAttribute("role","button"),r.removeAttribute("aria-selected"))}),cr(()=>{n()?(r.setAttribute("aria-disabled","true"),r.tabIndex=-1):(r.removeAttribute("aria-disabled"),r.tabIndex<0&&(r.tabIndex=0))});let s=en(()=>t()==="filter"&&o()),l=en(()=>s()||t()==="input"&&o()),d=en(()=>[t()==="filter"?"filter":"",l()?"selected":"",s()?"checked":"",i()?"with-lead":"",a()?"with-dismiss":""].filter(Boolean).join(" ")),c=()=>{n()||t()==="filter"&&(o.set(!o()),r.emit("change",{selected:o()}))};r.addEventListener("keydown",f=>{f.key!=="Enter"&&f.key!==" "||f.target===r&&(f.preventDefault(),c(),t()!=="filter"&&r.click())});let p=f=>{if(f.stopPropagation(),n())return;r.inert=!0;let u=r.getBoundingClientRect().width,C=ie(r,[{inlineSize:`${u}px`,opacity:1},{inlineSize:"0px",opacity:0}],{duration:"short4",easing:"emphasizedAccelerate"});ko(C).then(()=>r.emit("dismiss"))},m=ee(s,()=>Eo`<ui-icon name="check"></ui-icon>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short3",exitDuration:"short2"}),g=en(()=>t()==="filter"||!!i());return Eo`
      <span class=${d}>
        <span class="control" part="control" @click=${c}
              ref=${f=>G(f,{disabled:n})}>
          <span class="layer" aria-hidden="true"></span>
          ${()=>g()?Eo`<span class=${()=>`lead${s()||i()?" on":""}`}>
                ${m}
                ${()=>i()&&!s()?Eo`<ui-icon name=${i}></ui-icon>`:null}
              </span>`:null}
          <span class="label"><slot></slot></span>
          ${()=>a()?Eo`<ui-icon-button class="dismiss" icon="close" label="Remove"
                                   ?disabled=${n} @click=${p}></ui-icon-button>`:null}
        </span>
      </span>`}});import{define as Ll,html as Vl,css as El,vars as Al,signal as Fl,effect as dr,onCleanup as Dl}from"../core/alacris.js";var Hl=Al("ui-chip-set",{gap:e.space(2)}),Bl=El`
  :host {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: ${Hl.gap};
  }
`;Ll("ui-chip-set",{props:{label:"",multi:!1},styles:[z,Bl],setup({label:t,multi:o},n){let i=Fl(!1);dr(()=>{i()?(n.setAttribute("role","listbox"),n.setAttribute("aria-multiselectable",String(o()))):(n.setAttribute("role","group"),n.removeAttribute("aria-multiselectable"))}),dr(()=>{t()?n.setAttribute("aria-label",t()):n.removeAttribute("aria-label")});let a=Oe(n,{selector:"ui-chip",orientation:"both",skip:d=>!!d.disabled||d.hasAttribute("disabled")});Dl(()=>a.destroy());let r=()=>[...n.querySelectorAll("ui-chip")],s=d=>{let c=d.value;return c==null||c===""?d.getAttribute("value")||"":String(c)},l=()=>{i.set(r().some(d=>(d.variant??d.getAttribute("variant"))==="filter")),a.refresh()};return n.addEventListener("change",d=>{let c=d.target;if(!(!(c instanceof Element)||c.tagName!=="UI-CHIP")&&!o())if(d.stopPropagation(),d.detail?.selected){for(let p of r())p!==c&&(p.selected=!1);n.emit("change",{value:s(c)})}else n.emit("change",{value:""})}),Vl`<slot ref=${d=>{d.addEventListener("slotchange",l),l()}}></slot>`}});import{define as Pl,html as gt,css as Rl,vars as Tl,computed as at,signal as co,effect as tn,onCleanup as Il,each as pr,untrack as on}from"../core/alacris.js";var oe=Tl("ui-chip-field",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,errorFg:e.color.error,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",chipHeight:"32px",chipRadius:e.radius.sm,chipFont:e.type.labelLg,chipFg:e.color.onSurfaceVariant,chipLabelFg:e.color.onSurface,chipOutline:e.color.outlineVariant,chipSelectedBg:e.color.secondaryContainer,chipSelectedFg:e.color.onSecondaryContainer,panelBg:e.color.surfaceContainer}),Ol={remove:"Remove {label}",create:"Create \u201C{query}\u201D",added:"{label} added",removed:"{label} removed",showOptions:"Show options",hideOptions:"Hide options",options:"Options"},ql={primary:[e.color.primaryContainer,e.color.onPrimaryContainer],secondary:[e.color.secondaryContainer,e.color.onSecondaryContainer],tertiary:[e.color.tertiaryContainer,e.color.onTertiaryContainer],error:[e.color.errorContainer,e.color.onErrorContainer]},ur=t=>{if(!t)return null;let o=ql[t];return o?{"--_tint-bg":o[0],"--_tint-fg":o[1]}:{"--_tint-bg":`color-mix(in srgb, ${t} 22%, transparent)`,"--_tint-fg":e.color.onSurface}},Ao=t=>String(t).normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase(),po=(t,o)=>String(t).replace(/\{(\w+)\}/g,(n,i)=>i in o?o[i]:n),Nl=(t,o)=>!!t&&!!o&&t.length===o.length&&t.every((n,i)=>n===o[i]),Wl=Rl`
  :host { display: block; inline-size: 240px; }
  .root { display: block; position: relative; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    min-block-size: calc(${oe.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)} ${e.space(1)};
    border-radius: ${oe.radius};
    font: ${oe.font};
    color: ${oe.fg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  .filled .field {
    background: ${oe.bg};
    border-start-start-radius: ${oe.radius};
    border-start-end-radius: ${oe.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled.focused .field::after { block-size: 2px; background: ${oe.accent}; }
  .filled.error .field::after { background: ${oe.errorFg}; }
  .filled .filled-hover {
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(.focused):not(.error):not(.disabled) .filled-hover {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(.focused):not(.error):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  /* Outlined: a fieldset draws the border; its legend opens the label notch
     (the same geometry as <ui-text-field>). */
  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${oe.outlineColor};
    border-radius: ${oe.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: inherit;
    font-size: 0.75rem;
    letter-spacing: inherit;
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: 4px 5px;
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined.focused fieldset { border-width: 2px; border-color: ${oe.accent}; }
  .outlined.error fieldset { border-color: ${oe.errorFg}; }
  .root:hover:not(.focused):not(.error) fieldset { border-color: ${e.color.onSurface}; }

  /* The label sits on the first row's centre line, so a field grown by
     wrapped chips keeps it where a one-row field has it. */
  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: calc((${oe.height} + var(--ui-density, 0) * 4px) / 2);
    translate: 0 -50%;
    color: ${oe.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    z-index: 2;
    white-space: nowrap;
    transition: inset-block-start ${e.duration.short3} ${e.easing.standard},
                inset-inline-start ${e.duration.short3} ${e.easing.standard},
                translate ${e.duration.short3} ${e.easing.standard},
                font-size ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  .with-leading .label { inset-inline-start: calc(${e.space(4)} + 1.5rem + ${e.space(2)}); }
  .filled.floating .label { translate: 0 calc(-50% - 16px); font-size: 0.75rem; }
  .outlined.floating .label {
    inset-inline-start: ${e.space(4)};
    inset-block-start: 0;
    translate: 0 -50%;
    font-size: 0.75rem;
  }
  .focused .label { color: ${oe.accent}; }
  .error .label { color: ${oe.errorFg}; }

  /* Chips and the input share the rows: (56 - 32) / 2 above and below one row. */
  .content {
    flex: 1;
    min-inline-size: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: ${e.space(2)};
    padding-block: calc((${oe.height} - ${oe.chipHeight}) / 2);
  }
  /* Filled with a label: the rows start under the floated label. */
  .filled.has-label .content { padding-block: 21px 3px; }
  .chips { display: contents; }

  input {
    flex: 1 0 4rem;
    min-inline-size: 0;
    block-size: calc(${oe.chipHeight} + var(--ui-density, 0) * 4px);
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  input::placeholder { color: ${oe.labelFg}; opacity: 0; transition: opacity ${e.duration.short2} linear; }
  .floating input::placeholder { opacity: 1; }

  .chip {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    max-inline-size: 100%;
    min-inline-size: 0;
    block-size: calc(${oe.chipHeight} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(3)} ${e.space(1)};
    border: 1px solid ${oe.chipOutline};
    border-radius: ${oe.chipRadius};
    font: ${oe.chipFont};
    letter-spacing: ${e.tracking.labelLg};
    color: ${oe.chipFg};
    background: transparent;
    cursor: default;
    transition: background-color ${e.duration.short2} ${e.easing.standard},
                border-color ${e.duration.short2} ${e.easing.standard};
    --ui-icon-size: 1.125rem;
  }
  .chip .chip-label {
    min-inline-size: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: ${oe.chipLabelFg};
  }
  .chip.tinted { background: var(--_tint-bg); border-color: transparent; }
  .chip.tinted, .chip.tinted .chip-label { color: var(--_tint-fg); }
  .chip-layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .chip:hover .chip-layer { opacity: ${e.state.hover}; }
  /* Its remove button holds the keyboard: the MD3 selected input chip. */
  .chip:has(.chip-remove:focus-visible) {
    background: ${oe.chipSelectedBg};
    border-color: transparent;
    outline: var(--ui-focus-ring);
    outline-offset: var(--ui-focus-ring-offset);
  }
  .chip:has(.chip-remove:focus-visible) .chip-label { color: ${oe.chipSelectedFg}; }
  .chip.tinted:has(.chip-remove:focus-visible) { background: var(--_tint-bg); }
  .chip-remove {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    inline-size: 24px;
    block-size: 24px;
    margin: 0;
    margin-inline-start: ${e.space(1)};
    padding: 0;
    border: none;
    border-radius: ${e.radius.full};
    background: transparent;
    color: inherit;
    cursor: pointer;
    outline: none;
  }
  .chip-remove .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .chip-remove:hover .layer { opacity: ${e.state.hover}; }
  .chip-remove:active .layer { opacity: ${e.state.pressed}; }

  /* The dropdown indicator: a 24px icon in a 40px target at the end edge,
     where <ui-date-picker> has its calendar button. */
  .toggle {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    inline-size: 40px;
    block-size: 40px;
    margin: 0;
    padding: 0;
    border: none;
    border-radius: ${e.radius.full};
    background: transparent;
    color: ${oe.labelFg};
    cursor: pointer;
    outline: none;
  }
  ${X(".toggle")}
  .toggle .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .toggle:hover .layer { opacity: ${e.state.hover}; }
  .toggle:active .layer { opacity: ${e.state.pressed}; }
  .toggle ui-icon { transition: rotate ${e.duration.short3} ${e.easing.standard}; }
  .expanded .toggle ui-icon { rotate: 180deg; }
  ::slotted([slot]) { color: ${oe.labelFg}; }

  .below {
    display: flex;
    justify-content: space-between;
    gap: ${e.space(4)};
    padding-inline: ${e.space(4)};
    padding-block-start: ${e.space(1)};
    font: ${e.type.bodySm};
    letter-spacing: ${e.tracking.bodySm};
    color: ${oe.labelFg};
  }
  .error .below .msg { color: ${oe.errorFg}; }
  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }

  .panel {
    position: fixed;
    z-index: ${e.z.popup};
    min-inline-size: 112px;
    max-inline-size: calc(100vw - 16px);
    max-block-size: 40vh;
    max-block-size: 40dvh;
    overflow: auto;
    padding-block: ${e.space(2)};
    background: ${oe.panelBg};
    border-radius: ${e.radius.xs};
    box-shadow: ${e.elevation[2]};
    color: ${oe.fg};
    transform-origin: top center;
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] { margin: 0; inset: auto; border: none; }
  .opt {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    gap: ${e.space(3)};
    min-block-size: calc(48px + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(3)};
    font: ${oe.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${oe.fg};
    cursor: pointer;
    user-select: none;
    --ui-icon-size: 1.5rem;
  }
  .opt .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .opt:hover .layer { opacity: ${e.state.hover}; }
  .opt.active .layer { opacity: ${e.state.focus}; }
  .opt:active .layer { opacity: ${e.state.pressed}; }
  .opt[aria-selected='true'] { background: ${e.color.secondaryContainer}; color: ${e.color.onSecondaryContainer}; }
  .check { inline-size: 1.5rem; flex: none; display: inline-flex; }
  .opt-label { min-inline-size: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .opt-label.tinted {
    padding-inline: ${e.space(2)};
    border-radius: ${oe.chipRadius};
    font: ${oe.chipFont};
    letter-spacing: ${e.tracking.labelLg};
    line-height: 1.75rem;
    background: var(--_tint-bg);
    color: var(--_tint-fg);
  }
  .create { color: ${oe.accent}; }

  .sr {
    position: absolute;
    inline-size: 1px;
    block-size: 1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
`;Pl("ui-chip-field",{formAssociated:!0,props:{variant:"filled",label:"",value:"",options:[],multiple:!1,allowCreate:!1,placeholder:"",helper:"",error:"",disabled:!1,required:!1,name:"",strings:null},styles:[z,Wl],setup(t,o){let{variant:n,label:i,value:a,options:r,multiple:s,allowCreate:l,placeholder:d,helper:c,error:p,disabled:m,required:g,name:f,strings:u}=t,C=at(()=>({...Ol,...u()||{}})),h=at(()=>{let b=a(),R;if(Array.isArray(b))R=b;else if(b==null||b==="")R=[];else if(typeof b=="string"&&b.trim().startsWith("["))try{R=[].concat(JSON.parse(b))}catch{R=[b]}else R=[b];return R=[...new Set(R.filter(le=>le!=null&&le!=="").map(String))],s()?R:R.slice(0,1)},Nl),D,B=()=>h().join(",");B.set=()=>a.set(D),D=on(()=>a()),ze(o,{name:f,value:B,disabled:m});let L=at(()=>(r()||[]).map(b=>typeof b=="string"||typeof b=="number"?{value:String(b),label:String(b),color:""}:{value:String(b.value),label:b.label!=null?String(b.label):String(b.value),color:b.color||""})),V=at(()=>new Map(L().map(b=>[b.value,b]))),$=b=>V().get(b)??{value:b,label:b,color:""},A=co(""),v=co(!1),S=co(!1),y=co(!1),P=co(null),q=co(""),w=at(()=>{let b=[...L()];for(let R of h())V().has(R)||b.push($(R));return b}),N=b=>{let R=Ao(b.trim());return R?w().find(le=>Ao(le.label)===R||Ao(le.value)===R)??null:null},_=at(()=>{let b=A().trim(),R=Ao(b),le=w().filter(we=>!R||Ao(we.label).includes(R)).map(we=>({key:`o:${we.value}`,kind:"option",...we}));return b&&l()&&!N(b)&&le.push({key:"\0create",kind:"create",value:b,label:b,color:""}),le}),H=at(()=>_().findIndex(b=>b.key===P())),j=at(()=>v()&&!m()&&_().length>0),K=at(()=>S()||h().length>0||A()!==""||d()!==""),J=at(()=>["root",n(),K()&&"floating",S()&&"focused",j()&&"expanded",p()&&"error",m()&&"disabled",i()&&"has-label",y()&&"with-leading"].filter(Boolean).join(" ")),Y=null,F=null,se=null,be=null,Me=null;o.focus=b=>Y?.focus(b);let Ae=b=>q.set(q()===b?`${b}\xA0`:b),Ve=b=>{let R=s()?b:b[0]??"";a.set(R),o.emit("change",{value:R})},Ce=()=>{A.set(""),Y&&(Y.value="")},he=b=>{if(!b)return;let R=b.value;if(b.kind==="create"){if(R=b.value.trim(),!R)return;o.emit("create",{value:R})}let le=h().includes(R),we=b.kind==="create"?R:$(R).label;s()?(Ve(le?h().filter(Ie=>Ie!==R):[...h(),R]),Ae(po(le?C().removed:C().added,{label:we}))):(le||(Ve([R]),Ae(po(C().added,{label:we}))),v.set(!1)),Ce(),b.kind==="create"&&P.set(`o:${R}`)},Ke=b=>{Ve(h().filter(R=>R!==b)),Ae(po(C().removed,{label:$(b).label}))},E=()=>{if(j()&&H()>=0){let le=_()[H()];return A().trim()&&le.kind==="option"&&h().includes(le.value)?Ce():he(le),!0}let b=A().trim();if(!b)return!1;let R=N(b);return R?(he({kind:"option",...R}),!0):l()?(he({kind:"create",value:b}),!0):!1},W=b=>{let R=_();if(!R.length)return;let le=H(),we=le<0?b>0?0:R.length-1:(le+b+R.length)%R.length;P.set(R[we].key)},Q=()=>[...F?.querySelectorAll(".chip-remove")??[]],de=b=>{let R=Q();R.length&&R[Math.max(0,Math.min(b,R.length-1))].focus()},pe=!1,Ee=()=>{let b=A().trim(),R=b?N(b):null;P.set(R?`o:${R.value}`:b?_()[0]?.key??null:null)},I=b=>{if(b.stopPropagation(),pe)return;let R=b.target.value;if(s()&&R.includes(",")){let le=R.split(",");R=le.pop().replace(/^\s+/,"");for(let we of le){let Ie=we.trim();if(!Ie)continue;let Vt=N(Ie);Vt?h().includes(Vt.value)||he({kind:"option",...Vt}):l()&&he({kind:"create",value:Ie})}b.target.value=R}else s()&&!A()&&/^\s+/.test(R)&&(R=R.replace(/^\s+/,""),b.target.value=R);A.set(R),v.set(!0),Ee(),o.emit("input",{value:R})},ce=b=>{if(pe||b.isComposing)return;let R=je(o)?"ArrowRight":"ArrowLeft";switch(b.key){case"ArrowDown":b.preventDefault(),v()||v.set(!0),b.altKey||W(1);break;case"ArrowUp":b.preventDefault(),v()?W(-1):v.set(!0);break;case"Enter":E()&&b.preventDefault();break;case"Backspace":Y.value===""&&h().length&&(b.preventDefault(),v.set(!1),de(1/0));break;case"Tab":v.set(!1);break;default:b.key===R&&Y.selectionStart===0&&Y.selectionEnd===0&&h().length&&(b.preventDefault(),v.set(!1),de(1/0))}},Pe=(b,R)=>{let le=Q(),we=le.indexOf(b.currentTarget),Ie=je(o),Vt=Ie?"ArrowRight":"ArrowLeft",xo=Ie?"ArrowLeft":"ArrowRight";if(b.key==="Backspace"||b.key==="Delete"){b.preventDefault();let x=we===le.length-1;Ke(R),queueMicrotask(()=>h().length&&!(b.key==="Delete"&&x)?de(b.key==="Backspace"?we-1:we):Y?.focus())}else b.key===Vt?(b.preventDefault(),we>0&&de(we-1)):b.key===xo?(b.preventDefault(),we<le.length-1?de(we+1):Y?.focus()):b.key==="Escape"||b.key==="End"?(b.preventDefault(),b.stopPropagation(),Y?.focus()):b.key==="Home"&&(b.preventDefault(),de(0))},Ne=(b,R)=>{b.stopPropagation(),!m()&&(Ke(R),Y?.focus())},Bt=()=>S.set(!0),Ct=b=>{if(b.relatedTarget&&F?.contains(b.relatedTarget))return;S.set(!1),v.set(!1);let R=N(A());R&&!h().includes(R.value)&&he({kind:"option",...R}),Ce()},M=b=>{if(m())return;let R=b.composedPath();R.some(le=>le.classList?.contains("chip-remove")||le.classList?.contains("toggle"))||R.some(le=>le.getAttribute?.("slot")==="trailing"||le.getAttribute?.("slot")==="leading")||(Y?.focus(),v.set(!0))},re=b=>{b.stopPropagation(),!m()&&(v.set(!j()),Y?.focus())};tn(()=>{if(j())return Tt(()=>v.set(!1))}),tn(()=>{H()<0||!be||be.querySelector(".opt.active")?.scrollIntoView?.({block:"nearest"})}),tn(()=>{!j()&&Me&&(Me(),Me=null)}),tn(()=>{j()||P.set(null)}),Il(()=>Me?.());let ve=b=>Re(b,se,{placement:"bottom-start",matchWidth:!0,steadyWidth:!0,offset:4}),me=b=>{be=b,Me?.(),Me=ve(b),queueMicrotask(()=>{if(!(!b.isConnected||!j.peek())){try{b.showPopover?.()}catch{b.removeAttribute("popover")}Me?.(),Me=ve(b)}})},Xe=b=>gt`
      <div role="option" part="option"
           class=${()=>({opt:!0,active:P()===b().key,create:b().kind==="create"})}
           id=${()=>`opt-${_().findIndex(R=>R.key===b().key)}`}
           aria-selected=${()=>b().kind==="create"?null:String(h().includes(b().value))}
           @pointerdown=${R=>R.preventDefault()}
           @click=${()=>he(on(b))}>
        <span class="layer" aria-hidden="true"></span>
        ${()=>s()||b().kind==="create"?gt`<span class="check" aria-hidden="true">${()=>b().kind==="create"?gt`<ui-icon name="add"></ui-icon>`:h().includes(b().value)?gt`<ui-icon name="check"></ui-icon>`:null}</span>`:null}
        <span class=${()=>b().color&&b().kind!=="create"?"opt-label tinted":"opt-label"}
              style=${()=>b().kind==="create"?null:ur(b().color)} dir="auto">${()=>b().kind==="create"?po(C().create,{query:b().value}):b().label}</span>
      </div>`,Lt=()=>gt`
      <div class="panel" part="panel" popover="manual" role="listbox" id="listbox"
           aria-label=${()=>i()||C().options}
           aria-multiselectable=${()=>s()?"true":null}
           ref=${me}>
        ${pr(_,Xe,b=>b.key)}
      </div>`,Kt=b=>gt`
      <span class=${()=>$(b()).color?"chip tinted":"chip"} part="chip"
            style=${()=>ur($(b()).color)}>
        <span class="chip-layer" aria-hidden="true"></span>
        <span class="chip-label" dir="auto">${()=>$(b()).label}</span>
        <button class="chip-remove" type="button" tabindex="-1"
                aria-label=${()=>po(C().remove,{label:$(b()).label})}
                title=${()=>po(C().remove,{label:$(b()).label})}
                ?disabled=${m}
                ref=${R=>G(R,{disabled:m})}
                @pointerdown=${R=>R.preventDefault()}
                @click=${R=>Ne(R,on(b))}
                @keydown=${R=>Pe(R,on(b))}>
          <span class="layer" aria-hidden="true"></span>
          <ui-icon name="close"></ui-icon>
        </button>
      </span>`,Pt=at(()=>p()||c()||""),yo=at(()=>h().map(b=>$(b).label).join(", "));return gt`
      <div class=${J} ref=${b=>F=b} @focusin=${Bt} @focusout=${Ct}>
        <div class="field" part="field" ref=${b=>se=b} @click=${M}>
          ${()=>n()==="filled"?gt`<span class="filled-hover" aria-hidden="true"></span>`:null}
          ${()=>n()==="outlined"?gt`<fieldset aria-hidden="true"><legend><span>${i}${()=>g()?" *":""}</span></legend></fieldset>`:null}
          ${()=>i()?gt`<span class="label" part="label" id="label">${i}${()=>g()?" *":""}</span>`:null}
          <slot name="leading" ref=${b=>b.addEventListener("slotchange",()=>y.set(b.assignedElements().length>0))}></slot>
          <div class="content">
            <span class="chips">${pr(h,Kt,b=>b)}</span>
            <input part="input" role="combobox" ref=${b=>Y=b}
                   aria-autocomplete="list" aria-haspopup="listbox" aria-controls="listbox"
                   aria-expanded=${()=>String(j())}
                   aria-activedescendant=${()=>j()&&H()>=0?`opt-${H()}`:null}
                   aria-labelledby=${()=>i()?"label":null}
                   aria-label=${()=>i()?null:d()||null}
                   aria-describedby="selected describe"
                   aria-invalid=${()=>p()?"true":null}
                   placeholder=${()=>h().length?null:d()||null}
                   ?disabled=${m} ?required=${()=>g()&&!h().length}
                   autocomplete="off" autocapitalize="off" spellcheck="false"
                   @compositionstart=${()=>{pe=!0}}
                   @compositionend=${b=>{pe=!1,I(b)}}
                   @input=${I} @change=${b=>b.stopPropagation()} @keydown=${ce}>
          </div>
          <slot name="trailing">
            <button class="toggle" type="button" tabindex="-1"
                    aria-label=${()=>j()?C().hideOptions:C().showOptions}
                    title=${()=>j()?C().hideOptions:C().showOptions}
                    aria-controls="listbox" aria-expanded=${()=>String(j())}
                    ?disabled=${m}
                    ref=${b=>G(b,{disabled:m})}
                    @pointerdown=${b=>b.preventDefault()} @click=${re}>
              <span class="layer" aria-hidden="true"></span>
              <ui-icon name="arrow-drop-down"></ui-icon>
            </button>
          </slot>
        </div>
        ${()=>Pt()?gt`<span class="below" part="helper"><span class="msg" role=${()=>p()?"alert":null}>${Pt}</span></span>`:null}
        <span class="sr" id="selected">${yo}</span>
        <span class="sr" id="describe">${Pt}</span>
        <span class="sr" aria-live="polite">${q}</span>
        ${ee(j,Lt,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2",enterEasing:"emphasizedDecelerate",exitEasing:"emphasizedAccelerate",onEntered:()=>o.emit("open",null,Se),onExited:()=>{be=null,o.emit("close",null,Se)}})}
      </div>`}});import{define as jl,html as xt,css as _l,vars as Ul,computed as tt,signal as bt,effect as Fo,onCleanup as Kl}from"../core/alacris.js";var Xl=/^(\d{4})-(\d{2})-(\d{2})$/,rn=t=>String(t).padStart(2,"0"),qt=t=>`${t.getFullYear()}-${rn(t.getMonth()+1)}-${rn(t.getDate())}`,Qe=t=>{let o=Xl.exec(t||"");if(!o)return null;let n=new Date(+o[1],+o[2]-1,+o[3]);return n.getFullYear()===+o[1]&&n.getMonth()===+o[2]-1&&n.getDate()===+o[3]?n:null},mo=t=>t||void 0,Yt=(t,o)=>{let n=Qe(t);return n?new Intl.DateTimeFormat(mo(o),{dateStyle:"medium"}).format(n):""},nn=(t,o,n)=>{let i=Yt(t,n),a=Yt(o,n);return i&&a?`${i} \u2013 ${a}`:i||a||""},Yl=(t,o)=>new Intl.DateTimeFormat(mo(o),{month:"long",year:"numeric"}).format(t),Gl=(t,o)=>{let n=Qe(t);return n?new Intl.DateTimeFormat(mo(o),{dateStyle:"full"}).format(n):""},Jl=(t,o=0)=>{let n=new Intl.DateTimeFormat(mo(t),{weekday:"narrow"});return Array.from({length:7},(i,a)=>n.format(new Date(2026,7,9+(o+a)%7)))},Ql=t=>{try{let o=new Intl.Locale(t||typeof navigator<"u"&&navigator.language||"en-US"),i=(typeof o.getWeekInfo=="function"?o.getWeekInfo():o.weekInfo)?.firstDay;return typeof i=="number"&&i>=1&&i<=7?i%7:0}catch{return 0}},gr=t=>String(t).normalize("NFD").replace(/[̀-ͯ]/g,"").toLowerCase().replace(/\.+$/,"").trim(),Nn=new Map,Zl=t=>{let o=t||"";if(Nn.has(o))return Nn.get(o);let n=[],i=[{month:"long"},{month:"short"},{day:"numeric",month:"long"},{day:"numeric",month:"short"}];for(let a of[mo(t),"en-US"])for(let r of i){let s;try{s=new Intl.DateTimeFormat(a,r)}catch{continue}for(let l=0;l<12;l++){let d=s.formatToParts(new Date(2026,l,15)).find(p=>p.type==="month"),c=d&&gr(d.value);c&&!/^\d+$/.test(c)&&n.push({name:c,m:l})}}return Nn.set(o,n),n},ec=(t,o,n)=>{let i=gr(t);if(!i||/^\d/.test(i))return-1;let a=Zl(o),r=n?a.find(s=>s.name===i):i.length>=3&&a.find(s=>s.name.startsWith(i));return r?r.m:-1},tc=t=>{try{let n=new Intl.DateTimeFormat(mo(t),{year:"numeric",month:"numeric",day:"numeric"}).formatToParts(new Date(2026,9,3)).map(i=>i.type).filter(i=>i==="day"||i==="month"||i==="year");return n.length===3?n:["month","day","year"]}catch{return["month","day","year"]}},fr=t=>t<100?2e3+t:t,mr=(t,o,n)=>{let i=`${String(t).padStart(4,"0")}-${rn(o)}-${rn(n)}`;return Qe(i)?i:null},_n=(t,o="",n=new Date)=>{let i=String(t??"").replace(/[  ]/g," ").trim();if(!i)return"";if(Qe(i))return i;let a=i.replace(/[年月日년월일]/g," ").split(/[\s/.,\-–]+/).filter(Boolean),r=a.filter(p=>/^\d+$/.test(p)),s=a.filter(p=>!/^\d+$/.test(p)),l=-1;for(let p of[!0,!1]){for(let m of s){let g=ec(m,o,p);if(g>=0){l=g;break}}if(l>=0)break}let d=tc(o);if(l>=0&&r.length>=1&&r.length<=2){let p,m;if(r.length===1)p=+r[0],m=n.getFullYear();else{let f=r.findIndex(u=>u.length>=3);if(f>=0)m=+r[f],p=+r[1-f];else{let u=d.indexOf("day")<d.indexOf("year");p=+r[u?0:1],m=fr(+r[u?1:0])}}let g=mr(m,l+1,p);if(g)return g}if(l<0&&(r.length===3||r.length===2)&&r.length===a.length){let p={};r.length===3&&r[0].length>=3?Object.assign(p,{year:+r[0],month:+r[1],day:+r[2]}):r.length===3?(d.forEach((g,f)=>p[g]=+r[f]),p.year=fr(p.year)):(d.filter(g=>g!=="year").forEach((g,f)=>p[g]=+r[f]),p.year=n.getFullYear());let m=mr(p.year,p.month,p.day);if(m)return m}let c=new Date(i);return Number.isNaN(c.getTime())?null:qt(c)},oc=(t,o="",n=new Date)=>{let i=String(t??"").trim();if(!i)return{start:"",end:""};let a=/^(\d{4}-\d{2}-\d{2})\s*\/\s*(\d{4}-\d{2}-\d{2})$/.exec(i),r=a?[a[1],a[2]]:i.split(/\s*[–—→]\s*|\s+-\s+|\s+to\s+/i);if(r.length!==2)return null;let s=_n(r[0],o,n),l=_n(r[1],o,n);return!s||!l?null:(l<s&&([s,l]=[l,s]),{start:s,end:l})},nc={previousMonth:"Previous month",nextMonth:"Next month",openCalendar:"Open calendar",closeCalendar:"Close calendar",chooseDate:"Choose date",selectDate:"Select date",selectDates:"Select dates",selectedDate:"Selected date",selectedDates:"Selected dates",ok:"OK",cancel:"Cancel",date:"Date"},uo=(t,o)=>{let n=Qe(t);return n?qt(new Date(n.getFullYear(),n.getMonth(),n.getDate()+o)):t},Wn=(t,o)=>{let n=Qe(t);if(!n)return t;let i=new Date(n.getFullYear(),n.getMonth()+o+1,0).getDate();return qt(new Date(n.getFullYear(),n.getMonth()+o,Math.min(n.getDate(),i)))},fo=t=>new Date(t.getFullYear(),t.getMonth(),1),jn=()=>qt(new Date),ic=(t,o,n,i,a,r="",s="",l=0)=>{let d=t.getFullYear(),c=t.getMonth(),p=(new Date(d,c,1).getDay()-l+7)%7,m=new Date(d,c,1-p),g=[];for(let f=0;f<42;f++){let u=new Date(m.getFullYear(),m.getMonth(),m.getDate()+f),C=qt(u),h=!!r&&C===r,D=!!s&&C===s;g.push({iso:C,day:u.getDate(),inMonth:u.getMonth()===c,selected:h||D||!r&&C===o,rangeStart:h,rangeEnd:D,inRange:!!(r&&s&&C>=r&&C<=s),today:C===a,disabled:!!(n&&C<n)||!!(i&&C>i)})}return g},ne=Ul("ui-date-picker",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,onAccent:e.color.onPrimary,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",panelBg:e.color.surfaceContainerHigh,panelRadius:e.radius.xl,dayRadius:e.radius.full,todayFg:e.color.primary,mutedFg:e.color.onSurfaceVariant,rangeBg:e.color.secondaryContainer,rangeFg:e.color.onSecondaryContainer,scrim:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),rc=_l`
  :host { display: block; inline-size: 240px; }
  :host([range]) { inline-size: 320px; }
  .range { inline-size: 100%; }
  .range .field { min-inline-size: 320px; }
  .root { display: block; position: relative; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    min-block-size: calc(${ne.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)} ${e.space(1)};
    border-radius: ${ne.radius};
    font: ${ne.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${ne.fg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  .filled .field {
    background: ${ne.bg};
    border-start-start-radius: ${ne.radius};
    border-start-end-radius: ${ne.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled:focus-within .field::after,
  .filled.open .field::after { block-size: 2px; background: ${ne.accent}; }
  .filled .field::before {
    content: '';
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::before {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${ne.outlineColor};
    border-radius: ${ne.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: ${ne.font};
    font-size: 0.75em;
    letter-spacing: calc(${e.tracking.bodyLg} * 0.75);
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: ${e.space(1)} calc(${e.space(1)} - 0.5px);
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined:focus-within fieldset,
  .outlined.open fieldset { border-width: 2px; border-color: ${ne.accent}; }
  .root:hover:not(:focus-within):not(.open) fieldset { border-color: ${e.color.onSurface}; }

  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: 50%;
    translate: 0 -50%;
    color: ${ne.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    transition: translate ${e.duration.short3} ${e.easing.standard},
                scale ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  :host(:dir(rtl)) .label { transform-origin: 100% 50%; }
  .filled.floating .label { translate: 0 calc(-50% - 16px); scale: 0.75; }
  .outlined.floating .label {
    translate: 0 calc(-50% - (${ne.height} + var(--ui-density, 0) * 4px) / 2);
    scale: 0.75;
  }
  :focus-within .label, .open .label { color: ${ne.accent}; }

  input {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  .filled.has-label input { padding-block-start: 18px; }
  input::placeholder { color: ${ne.labelFg}; opacity: 0; }
  .floating input::placeholder { opacity: 1; }

  .panel {
    position: fixed;
    z-index: ${e.z.popup};
    padding: ${e.space(3)} ${e.space(3)} ${e.space(4)};
    background: ${ne.panelBg};
    border-radius: ${ne.panelRadius};
    box-shadow: ${e.elevation[3]};
    color: ${ne.fg};
    overflow: auto;
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] {
    margin: 0;
    inset: auto;
    border: none;
  }
  ${$t(".overlay")}
  .overlay {
    z-index: ${e.z.popup};
    display: flex;
    align-items: center;
    justify-content: center;
    /* Inset-sized (the visible viewport, not 100vh), clear of the keyboard
       and screen cutouts. */
    ${Wo("24px")}
  }
  .overlay:popover-open {
    display: flex;
  }
  /* With the keyboard up every pixel counts: keep only a small margin. */
  .overlay[data-keyboard] {
    padding-top: calc(var(--ui-vv-top, 0px) + max(8px, env(safe-area-inset-top, 0px)));
    padding-bottom: calc(var(--ui-vv-bottom, 0px) + 8px);
  }
  .scrim { position: absolute; inset: 0; background: ${ne.scrim}; }
  .modal-surface {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: ${e.space(2)};
    padding: ${e.space(6)} ${e.space(3)} ${e.space(3)};
    background: ${ne.panelBg};
    border-radius: ${ne.panelRadius};
    box-shadow: ${e.elevation[3]};
    color: ${ne.fg};
    min-inline-size: min(360px, 100%);
    max-inline-size: 100%;
    max-block-size: 100%;
    min-block-size: 0;
    overflow: auto;
    overscroll-behavior: contain;
  }
  /* On a short (landscape) screen the calendar scrolls; OK/Cancel stay put. */
  .modal-body {
    flex: 1 1 auto;
    min-block-size: 0;
    overflow: auto;
    overscroll-behavior: contain;
    display: flex;
    flex-direction: column;
    gap: ${e.space(2)};
  }
  .modal-surface .actions { flex: none; }
  .headline {
    padding-inline: ${e.space(3)};
    font: ${e.type.labelMd};
    letter-spacing: ${e.tracking.labelMd};
    color: ${ne.mutedFg};
  }
  .picked {
    padding-inline: ${e.space(3)};
    padding-block-end: ${e.space(2)};
    font: ${e.type.headlineMd};
    letter-spacing: ${e.tracking.headlineMd};
  }
  .actions {
    display: flex;
    justify-content: flex-end;
    gap: ${e.space(2)};
    padding-inline: ${e.space(1)};
  }

  .cal-header {
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    padding-inline: ${e.space(2)};
    min-block-size: 48px;
  }
  .month {
    flex: 1;
    font: ${e.type.titleSm};
    letter-spacing: ${e.tracking.titleSm};
  }
  .weekdays, .cal-row {
    display: grid;
    grid-template-columns: repeat(7, 40px);
    justify-content: center;
  }
  .days {
    display: flex;
    flex-direction: column;
    align-items: center;
  }
  .weekday {
    display: grid;
    place-items: center;
    block-size: 40px;
    font: ${e.type.labelSm};
    letter-spacing: ${e.tracking.labelSm};
    color: ${ne.mutedFg};
  }
  .day {
    position: relative;
    isolation: isolate;
    display: grid;
    place-items: center;
    inline-size: 40px;
    block-size: 40px;
    margin: 0;
    padding: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: ${e.type.bodySm};
    letter-spacing: ${e.tracking.bodySm};
    color: ${ne.fg};
    cursor: pointer;
  }
  .day .text {
    position: relative;
    z-index: 2;
  }
  .day .layer {
    position: absolute; inset: 0; z-index: 3;
    border-radius: ${ne.dayRadius}; background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .day:hover .layer { opacity: ${e.state.hover}; }
  .day:active .layer { opacity: ${e.state.pressed}; }
  .day:focus-visible { outline: ${e.focus.ring}; outline-offset: -2px; }
  .day.outside { color: ${ne.mutedFg}; }

  /* In-range connector track */
  .day.in-range { color: ${ne.rangeFg}; }
  .day.in-range::before {
    content: '';
    position: absolute;
    inset: 0;
    background: ${ne.rangeBg};
    z-index: 0;
    pointer-events: none;
  }
  .day.in-range.range-start::before {
    inset-inline-start: 50%;
    inset-inline-end: 0;
  }
  .day.in-range.range-end::before {
    inset-inline-start: 0;
    inset-inline-end: 50%;
  }
  .day.in-range:nth-child(7n + 1)::before {
    border-start-start-radius: ${ne.dayRadius};
    border-end-start-radius: ${ne.dayRadius};
  }
  .day.in-range:nth-child(7n)::before {
    border-start-end-radius: ${ne.dayRadius};
    border-end-end-radius: ${ne.dayRadius};
  }
  .day.in-range.range-start.range-end::before { display: none; }

  /* Selected circular badge */
  .day.selected {
    color: ${ne.onAccent};
    font-weight: 500;
  }
  .day.selected::after {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: ${ne.dayRadius};
    background: ${ne.accent};
    z-index: 1;
    pointer-events: none;
    transition: background-color ${e.duration.short4} ${e.easing.standard};
  }

  /* Today outline indicator */
  .day.today:not(.selected) {
    color: ${ne.todayFg};
  }
  .day.today:not(.selected)::after {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: ${ne.dayRadius};
    border: 1px solid ${ne.todayFg};
    box-sizing: border-box;
    z-index: 1;
    pointer-events: none;
  }

  .day:disabled {
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
    cursor: default;
    pointer-events: none;
  }

  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
`;jl("ui-date-picker",{formAssociated:!0,props:{label:"",value:"",range:!1,start:"",end:"",variant:"filled",presentation:"docked",min:"",max:"",locale:"",firstDay:-1,strings:null,disabled:!1,required:!1,name:"",placeholder:""},styles:[z,rc],setup(t,o){let{label:n,value:i,range:a,start:r,end:s,variant:l,presentation:d,min:c,max:p,locale:m,firstDay:g,strings:f,disabled:u,required:C,name:h,placeholder:D}=t;ze(o,{name:h,value:i,disabled:u});let B=tt(()=>({...nc,...f()||{}})),L=tt(()=>{let k=Number(g());return Number.isInteger(k)&&k>=0&&k<=6?k:Ql(m())}),V=bt(""),$=()=>{let k=o.getAttribute("aria-label");k!=null&&(V.set(k),o.removeAttribute("aria-label"))};$();let A=typeof MutationObserver=="function"?new MutationObserver($):null;A?.observe(o,{attributes:!0,attributeFilter:["aria-label"]});let v=bt(!1),S=bt(!1),y=bt(""),P=bt(fo(Qe(i()||r())||new Date)),q=bt(i()),w=bt(r()),N=bt(s()),_=bt(""),H=bt(jn()),j=bt(!1),K=null,J=null,Y=null,F=null,se=null,be=null;Fo(()=>{if(a()){let Z=[r(),s()].filter(Boolean).join("/");i.peek()!==Z&&i.set(Z),y.set(nn(r(),s(),m())||Z);let ye=Qe(r());ye&&!v()&&P.set(fo(ye));return}let k=i();y.set(Yt(k,m())||k);let U=Qe(k);U&&!v()&&P.set(fo(U))});let Me=tt(()=>S()||y()!==""||D()!==""||v()),Ae=tt(()=>["root",l(),a()&&"range",Me()&&"floating",v()&&"open",u()&&"disabled",n()&&"has-label"].filter(Boolean).join(" ")),Ve=tt(()=>d()==="modal"&&v()?q():i()),Ce=tt(()=>a()&&v()?w():r()),he=tt(()=>a()&&v()?N():s()),Ke=tt(()=>ic(P(),Ve(),c(),p(),jn(),a()?Ce():"",a()?he():"",L())),E=tt(()=>Yl(P(),m())),W=tt(()=>Jl(m(),L())),Q=tt(()=>a()?nn(Ce(),he(),m())||B().selectedDates:Yt(Ve(),m())||B().selectedDate),de=tt(()=>{let k=P();return!!c()&&qt(new Date(k.getFullYear(),k.getMonth(),0))<c()}),pe=tt(()=>{let k=P();return!!p()&&qt(new Date(k.getFullYear(),k.getMonth()+1,1))>p()}),Ee=k=>!!(c()&&k<c())||!!(p()&&k>p()),I=k=>c()&&k<c()?c():p()&&k>p()?p():k,ce=(k,{close:U=!0}={})=>{k!==i()&&(i.set(k),o.emit("change",{value:k})),y.set(Yt(k,m())||k),U&&M()},Pe=(k,U,{close:Z=!0}={})=>{r.set(k),s.set(U);let ye=[k,U].filter(Boolean).join("/");i.set(ye),o.emit("change",{start:k,end:U,value:ye}),y.set(nn(k,U,m())||ye),Z&&M()},Ne=null,Bt=k=>{if(!(!k||Ee(k)||k===Ne)){if(Ne=k,setTimeout(()=>{Ne=null},0),H.set(k),a()){let U=_();if(!U||k===U){_.set(k),w.set(k),N.set(""),y.set(Yt(k,m())||k);return}let Z=U,ye=k;ye<Z&&(Z=k,ye=U),_.set(""),w.set(Z),N.set(ye),d()!=="modal"&&Pe(Z,ye);return}if(d()==="modal"){q.set(k);return}ce(k)}},Ct=()=>{if(u()||v())return;let k=a()?r():i(),U=Qe(k)||new Date;P.set(fo(U)),q.set(i()),w.set(r()),N.set(s()),_.set(a()&&r()&&!s()?r():"");let Z=I(Qe(k)?k:jn());H.set(Z),Z.slice(0,7)!==qt(U).slice(0,7)&&P.set(fo(Qe(Z))),j.set(je(o)),v.set(!0)},M=()=>{if(!v.peek())return;let k=o.shadowRoot?.activeElement,U=!!k&&k!==J&&!K?.contains(k);v.set(!1),U&&J?.focus({preventScroll:!0})},re=k=>{k?.stopPropagation(),v()?M():Ct()},ve=k=>o.shadowRoot?.querySelector(`.day[data-iso="${k}"]`),me=()=>ve(H.peek())?.focus({preventScroll:!0}),Xe=()=>queueMicrotask(()=>queueMicrotask(()=>{v.peek()&&me()})),Lt=k=>{let U=I(k);H.set(U);let Z=Qe(U),ye=P();(Z.getFullYear()!==ye.getFullYear()||Z.getMonth()!==ye.getMonth())&&P.set(fo(Z)),me()},Kt=k=>{let U=P();P.set(new Date(U.getFullYear(),U.getMonth()+k,1)),H.set(I(Wn(H(),k)))},Pt=k=>{let U=H(),Z=Qe(U);if(!Z)return;let ye=je(o)?1:-1,Ye=(Z.getDay()-L()+7)%7,We;switch(k.key){case"ArrowLeft":We=uo(U,ye);break;case"ArrowRight":We=uo(U,-ye);break;case"ArrowUp":We=uo(U,-7);break;case"ArrowDown":We=uo(U,7);break;case"Home":We=uo(U,-Ye);break;case"End":We=uo(U,6-Ye);break;case"PageUp":We=Wn(U,k.shiftKey?-12:-1);break;case"PageDown":We=Wn(U,k.shiftKey?12:1);break;default:return}k.preventDefault(),k.stopPropagation(),Lt(We)},yo=k=>{y.set(k.target.value),o.emit("input",{value:k.target.value})},b=()=>y.set(a()?nn(r(),s(),m())||i():Yt(i(),m())||i()),R=k=>{if(a()){let Z=oc(y(),m());return!Z||Z.start&&(Ee(Z.start)||Ee(Z.end))?!1:(Z.start!==r()||Z.end!==s()?Pe(Z.start,Z.end,{close:k}):b(),k&&M(),!0)}let U=_n(y(),m());return U===null||U&&Ee(U)?!1:(U!==i()?ce(U,{close:k}):b(),k&&M(),!0)},le=()=>{S.set(!1),R(!1)||b()},we=k=>{k.key==="ArrowDown"&&k.altKey?(k.preventDefault(),Ct(),Xe()):k.key==="ArrowDown"&&v()?(k.preventDefault(),me()):k.key==="F4"?(k.preventDefault(),v()?M():(Ct(),Xe())):k.key==="Enter"?(k.preventDefault(),R(!0)):k.key==="Escape"&&v()&&(k.preventDefault(),M())};o.showPicker=()=>Ct(),o.focus=k=>J?.focus(k),Fo(()=>{if(!v())return;let k=Z=>{Z.composedPath().includes(o)||M()},U=Tt(M);return document.addEventListener("pointerdown",k),()=>{document.removeEventListener("pointerdown",k),U()}}),Fo(()=>{v()&&d()==="modal"?(be=et(),queueMicrotask(()=>{v()&&!se&&(se=ut(o))})):(Y?.isConnected&&ie(Y,O.scaleOut,{duration:"short4",easing:"emphasizedAccelerate"}),se?.(),se=null,be?.(),be=null)}),Fo(()=>{!v()&&F&&(F(),F=null)});let Ie=null;Kl(()=>{F?.(),se?.(),be?.(),Ie?.(),A?.disconnect()});let Vt=k=>["day",!k.inMonth&&"outside",k.selected&&"selected",k.today&&"today",k.inRange&&"in-range",k.rangeStart&&"range-start",k.rangeEnd&&"range-end"].filter(Boolean).join(" "),xo=k=>xt`
      <button type="button" part="day" role="gridcell"
              class=${Vt(k)}
              data-iso=${k.iso}
              tabindex=${k.iso===H.peek()?"0":"-1"}
              aria-label=${Gl(k.iso,m.peek())}
              aria-selected=${k.selected?"true":"false"}
              ?disabled=${k.disabled}
              @click=${()=>Bt(k.iso)}>
        <span class="layer" aria-hidden="true"></span>
        <span class="text" aria-hidden="true">${k.day}</span>
      </button>`,x=()=>{let k=Ke(),U=[];for(let Z=0;Z<k.length;Z+=7)U.push(xt`<div class="cal-row" role="row">${k.slice(Z,Z+7).map(xo)}</div>`);return xt`
        <div class="cal" role="grid" aria-label=${()=>E()} @keydown=${Pt}>
          <div class="weekdays" role="row">${()=>W().map(Z=>xt`<span class="weekday" role="columnheader">${Z}</span>`)}</div>
          <div class="days">${U}</div>
        </div>`};Fo(()=>{let k=a()?Ce():"",U=a()?he():"",Z=Ve(),ye=a(),Ye=H();if(Ke(),!v())return;let We=()=>{let hi=o.shadowRoot;if(!hi)return;let $i=null,yn=null;for(let it of hi.querySelectorAll(".day")){let Rt=it.getAttribute("data-iso");if(!Rt)continue;let yi=!!(ye&&k&&Rt===k),xi=!!(ye&&U&&Rt===U),ki=!!(yi||xi||!ye&&Rt===Z||!k&&Rt===Z);it.classList.toggle("selected",ki),it.classList.toggle("in-range",!!(k&&U&&Rt>=k&&Rt<=U)),it.classList.toggle("range-start",yi),it.classList.toggle("range-end",xi),it.setAttribute("aria-selected",ki?"true":"false"),it.tabIndex=-1,Rt===Ye&&!it.disabled&&($i=it),!yn&&!it.disabled&&!it.classList.contains("outside")&&(yn=it)}let vi=$i||yn;vi&&(vi.tabIndex=0)};We(),queueMicrotask(We)});let T=k=>{F?.(),d()!=="modal"&&(F=Re(k,K,{placement:"bottom-start",offset:4}),queueMicrotask(()=>{if(!(!k.isConnected||!v.peek())){try{k.showPopover?.()}catch{k.removeAttribute("popover")}F?.(),F=Re(k,K,{placement:"bottom-start",offset:4})}}))},te=()=>xt`
      <div class="cal-header">
        <span class="month">${E}</span>
        <ui-icon-button icon=${()=>j()?"chevron-right":"chevron-left"} label=${()=>B().previousMonth}
                        ?disabled=${de} @click=${()=>Kt(-1)}></ui-icon-button>
        <ui-icon-button icon=${()=>j()?"chevron-left":"chevron-right"} label=${()=>B().nextMonth}
                        ?disabled=${pe} @click=${()=>Kt(1)}></ui-icon-button>
      </div>`,ue=()=>xt`
      <div class="panel" part="panel" popover="manual" role="dialog" aria-label=${()=>n()||V()||B().chooseDate}
           ref=${T}>
        ${te()}
        ${x}
      </div>`,fe=k=>{Y=k,pt(ie(k,O.scaleIn,{duration:"medium2",easing:"emphasizedDecelerate"}))},dt=k=>{Ie?.(),Ie=Ze(k,o),queueMicrotask(()=>{try{k.isConnected&&k.showPopover?.()}catch{}})},Et=()=>xt`
      <div class="overlay" popover="manual" ref=${dt}>
        <div class="scrim" aria-hidden="true" @click=${M}></div>
        <div class="modal-surface" part="panel" role="dialog" aria-modal="true"
             aria-label=${()=>n()||V()||B().chooseDate}
             ref=${fe}>
          <div class="modal-body">
            <div class="headline">${()=>a()?B().selectDates:B().selectDate}</div>
            <div class="picked">${Q}</div>
            ${te()}
            ${x}
          </div>
          <div class="actions">
            <ui-button variant="text" @click=${M}>${()=>B().cancel}</ui-button>
            <ui-button variant="text" @click=${()=>a()?Pe(w(),N()):ce(q())}>${()=>B().ok}</ui-button>
          </div>
        </div>
      </div>`;return xt`
      <div class=${Ae}>
        <div class="field" part="field" ref=${k=>K=k}>
          ${()=>l()==="outlined"?xt`<fieldset aria-hidden="true"><legend><span>${n}${()=>C()?" *":""}</span></legend></fieldset>`:null}
          ${()=>n()?xt`<span class="label" part="label" id="field-label">${n}${()=>C()?" *":""}</span>`:null}
          <input part="input" role="combobox" .value=${y} ref=${k=>J=k}
                 placeholder=${()=>D()||null}
                 ?disabled=${u} ?required=${C}
                 aria-labelledby=${()=>n()?"field-label":null}
                 aria-label=${()=>n()?null:V()||D()||B().date}
                 aria-haspopup="dialog" aria-expanded=${()=>String(v())}
                 autocomplete="off"
                 @input=${yo} @focus=${()=>S.set(!0)} @blur=${le}
                 @keydown=${we}>
          <ui-icon-button icon="calendar" label=${()=>v()?B().closeCalendar:B().openCalendar}
                          ?disabled=${u} @click=${re}></ui-icon-button>
        </div>
        ${ee(()=>v()&&d()!=="modal",ue,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short4",onEntered:()=>o.emit("open",null,Se),onExited:()=>o.emit("close",null,Se)})}
        ${ee(()=>v()&&d()==="modal",Et,{enter:O.fadeIn,exit:O.fadeOut,enterDuration:"medium2",exitDuration:"short4",onEntered:()=>o.emit("open",null,Se),onExited:()=>{Ie?.(),Ie=null,o.emit("close",null,Se)}})}
      </div>`}});import{define as ac,html as kt,css as sc,vars as lc,computed as st,signal as Gt,effect as an,onCleanup as cc,each as br}from"../core/alacris.js";var dc=/^(\d{1,2}):(\d{2})$/,Nt=t=>String(t).padStart(2,"0"),Do=(t,o)=>`${Nt((t%24+24)%24)}:${Nt((o%60+60)%60)}`,Xn=t=>{let o=dc.exec((t||"").trim());if(!o)return null;let n=+o[1],i=+o[2];return n>23||i>59?null:{h:n,m:i}},$r=t=>t||void 0,Un=(t,o,n)=>{let i=Xn(t);if(!i)return"";let a=new Date(2026,0,1,i.h,i.m);return new Intl.DateTimeFormat($r(o),{hour:"numeric",minute:"2-digit",hourCycle:n==="24"?"h23":"h12"}).format(a)},vr=t=>String(t).normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().replace(/\./g,"").replace(/[\u00a0\u202f\s]+/g," ").trim(),Kn=new Map,pc=t=>{let o=t||"";if(Kn.has(o))return Kn.get(o);let n=[{name:"am",pm:!1},{name:"pm",pm:!0},{name:"a",pm:!1},{name:"p",pm:!0}];try{let i=new Intl.DateTimeFormat($r(t),{hour:"numeric",hourCycle:"h12"});for(let[a,r]of[[9,!1],[21,!0]]){let s=i.formatToParts(new Date(2026,0,1,a)).find(d=>d.type==="dayPeriod"),l=s&&vr(s.value);l&&!n.some(d=>d.name===l)&&n.push({name:l,pm:r})}}catch{}return n.sort((i,a)=>a.name.length-i.name.length),Kn.set(o,n),n},uc=(t,o="")=>{let n=vr(t??"");if(!n)return"";let i=null;for(let l of pc(o)){if(n.endsWith(l.name)){let d=n.slice(0,-l.name.length);if(/[\d\s]$/.test(d)){i=l.pm,n=d.trim();break}}if(n.startsWith(l.name)){let d=n.slice(l.name.length);if(/^[\d\s]/.test(d)){i=l.pm,n=d.trim();break}}}let a,r,s;if(s=/^(\d{1,2})\s*[:.h]\s*(\d{2})$/.exec(n))a=+s[1],r=+s[2];else if(s=/^(\d{1,2})\s*h?$/.exec(n))a=+s[1],r=0;else if(s=/^(\d{3,4})$/.exec(n))a=Math.floor(+s[1]/100),r=+s[1]%100;else return null;if(r>59)return null;if(i!==null){if(a<1||a>12)return null;a=a%12+(i?12:0)}else if(a>23)return null;return Do(a,r)},fc={chooseTime:"Choose time",openTimePicker:"Open time picker",closeTimePicker:"Close time picker",hours:"Hours",minutes:"Minutes",hourValue:"{hour} hours",minuteValue:"{minute} minutes",am:"AM",pm:"PM",switchToInput:"Switch to text input",switchToClock:"Switch to clock",time:"Time"},hr=()=>{let t=new Date;return Do(t.getHours(),t.getMinutes())},ae=lc("ui-time-picker",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,labelFg:e.color.onSurfaceVariant,accent:e.color.primary,onAccent:e.color.onPrimary,outlineColor:e.color.outline,radius:e.radius.xs,font:e.type.bodyLg,height:"56px",panelBg:e.color.surfaceContainerHigh,panelRadius:e.radius.xl,digitBg:e.color.surfaceContainerHighest,selectedBg:e.color.primaryContainer,selectedFg:e.color.onPrimaryContainer}),mc=sc`
  :host { display: block; inline-size: 240px; }
  .root { display: block; position: relative; }
  .field {
    position: relative;
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    min-block-size: calc(${ae.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(4)} ${e.space(1)};
    border-radius: ${ae.radius};
    font: ${ae.font};
    letter-spacing: ${e.tracking.bodyLg};
    color: ${ae.fg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  .filled .field {
    background: ${ae.bg};
    border-start-start-radius: ${ae.radius};
    border-start-end-radius: ${ae.radius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
  }
  .filled .field::after {
    content: '';
    position: absolute;
    inset-inline: 0;
    inset-block-end: 0;
    block-size: 1px;
    background: ${e.color.onSurfaceVariant};
    transition: block-size ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .filled:focus-within .field::after,
  .filled.open .field::after { block-size: 2px; background: ${ae.accent}; }
  .filled .field::before {
    content: '';
    position: absolute; inset: 0; pointer-events: none;
    background: ${e.color.onSurface};
    opacity: 0;
    border-radius: inherit;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::before {
    opacity: ${e.state.hover};
  }
  .filled:hover:not(:focus-within):not(.open):not(.disabled) .field::after {
    background: ${e.color.onSurface};
  }

  fieldset {
    position: absolute;
    inset: -6px 0 0;
    margin: 0;
    padding: 0 calc(${e.space(3)} - 2px);
    min-inline-size: 0;
    box-sizing: border-box;
    appearance: none;
    border: 1px solid ${ae.outlineColor};
    border-radius: ${ae.radius};
    pointer-events: none;
    transition: border-color ${e.duration.short2} ${e.easing.standard},
                border-width ${e.duration.short2} ${e.easing.standard};
  }
  legend {
    float: unset;
    display: block;
    width: max-content;
    padding: 0;
    margin: 0;
    margin-inline-start: 0;
    white-space: nowrap;
    overflow: hidden;
    font: ${ae.font};
    font-size: 0.75em;
    letter-spacing: calc(${e.tracking.bodyLg} * 0.75);
    visibility: hidden;
    max-inline-size: 0.01px;
    height: 12px;
    line-height: 12px;
    transition: max-inline-size ${e.duration.short2} ${e.easing.standard};
  }
  legend span {
    padding-inline: ${e.space(1)} calc(${e.space(1)} - 0.5px);
    display: inline-block;
    opacity: 0;
    visibility: visible;
  }
  .outlined.floating legend {
    max-inline-size: 100%;
    transition: max-inline-size ${e.duration.short3} ${e.easing.standard};
  }
  .outlined:focus-within fieldset,
  .outlined.open fieldset { border-width: 2px; border-color: ${ae.accent}; }
  .root:hover:not(:focus-within):not(.open) fieldset { border-color: ${e.color.onSurface}; }

  .label {
    position: absolute;
    inset-inline-start: ${e.space(4)};
    inset-block-start: 50%;
    translate: 0 -50%;
    color: ${ae.labelFg};
    pointer-events: none;
    transform-origin: 0 50%;
    transition: translate ${e.duration.short3} ${e.easing.standard},
                scale ${e.duration.short3} ${e.easing.standard},
                color ${e.duration.short2} ${e.easing.standard};
  }
  :host(:dir(rtl)) .label { transform-origin: 100% 50%; }
  .filled.floating .label { translate: 0 calc(-50% - 16px); scale: 0.75; }
  .outlined.floating .label {
    translate: 0 calc(-50% - (${ae.height} + var(--ui-density, 0) * 4px) / 2);
    scale: 0.75;
  }
  :focus-within .label, .open .label { color: ${ae.accent}; }

  input {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  .filled.has-label input { padding-block-start: 18px; }
  input::placeholder { color: ${ae.labelFg}; opacity: 0; }
  .floating input::placeholder { opacity: 1; }

  .panel {
    position: fixed;
    z-index: ${e.z.popup};
    display: flex;
    flex-direction: column;
    gap: ${e.space(3)};
    padding: ${e.space(4)};
    min-inline-size: 320px;
    background: ${ae.panelBg};
    border-radius: ${ae.panelRadius};
    box-shadow: ${e.elevation[3]};
    color: ${ae.fg};
    overflow: auto;
  }
  /* In the top layer: drop the UA popover box; position() writes left/top. */
  .panel[popover] {
    margin: 0;
    inset: auto;
    border: none;
  }
  .face {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: ${e.space(1)};
  }
  .digit {
    min-inline-size: 72px;
    block-size: 64px;
    margin: 0;
    padding: 0;
    border: none;
    outline: none;
    appearance: none;
    border-radius: ${e.radius.sm};
    background: ${ae.digitBg};
    color: ${ae.fg};
    font: ${e.type.displaySm};
    letter-spacing: ${e.tracking.displaySm};
    cursor: pointer;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
  }
  .digit.active { background: ${ae.selectedBg}; color: ${ae.selectedFg}; }
  .digit:focus-visible { outline: ${e.focus.ring}; outline-offset: 2px; }
  .colon {
    font: ${e.type.displaySm};
    color: ${ae.fg};
    padding-inline: calc(${e.space(1)} / 2);
  }
  .period {
    display: flex;
    flex-direction: column;
    margin-inline-start: ${e.space(2)};
    border: 1px solid ${ae.outlineColor};
    border-radius: ${e.radius.xs};
    overflow: hidden;
  }
  .period button {
    min-inline-size: 48px;
    block-size: 32px;
    margin: 0;
    padding: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    color: ${ae.labelFg};
    font: ${e.type.labelMd};
    letter-spacing: ${e.tracking.labelMd};
    cursor: pointer;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
  }
  .period button.active { background: ${ae.selectedBg}; color: ${ae.selectedFg}; }
  .period button:focus-visible { outline: ${e.focus.ring}; outline-offset: -2px; }

  .grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: ${e.space(1)};
    transition: opacity ${e.duration.short4} ${e.easing.standard};
  }
  .grid.off {
    opacity: 0;
    pointer-events: none;
  }
  .choice {
    position: relative;
    isolation: isolate;
    block-size: 40px;
    margin: 0;
    padding: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    border-radius: ${e.radius.full};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${ae.fg};
    cursor: pointer;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
  }
  .choice .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit; background: currentColor; opacity: 0;
  }
  .choice:hover .layer { opacity: ${e.state.hover}; }
  .choice:active .layer { opacity: ${e.state.pressed}; }
  .choice.active { background: ${ae.accent}; color: ${ae.onAccent}; }
  .choice:focus-visible { outline: ${e.focus.ring}; outline-offset: -2px; }

  .dial {
    position: relative;
    inline-size: 256px;
    block-size: 256px;
    margin-inline: auto;
    border-radius: 50%;
    background: ${ae.digitBg};
  }
  .hand {
    position: absolute;
    inset-inline-start: 50%;
    inset-block-start: 50%;
    inline-size: 2px;
    block-size: 108px;
    margin-inline-start: -1px;
    margin-block-start: -108px;
    background: ${ae.accent};
    transform-origin: center bottom;
    pointer-events: none;
    z-index: 0;
    transition: transform ${e.duration.medium4} ${e.easing.emphasized};
  }
  .hand::after {
    content: '';
    position: absolute;
    inset-inline-start: 50%;
    inset-block-start: 0;
    inline-size: 40px;
    block-size: 40px;
    margin-inline-start: -20px;
    margin-block-start: -20px;
    border-radius: 50%;
    background: ${ae.accent};
  }
  .hub {
    position: absolute;
    inset: 0;
    margin: auto;
    inline-size: 8px;
    block-size: 8px;
    border-radius: 50%;
    background: ${ae.accent};
    pointer-events: none;
    z-index: 2;
  }
  .tick {
    position: absolute;
    inset: 0;
    z-index: 1;
    margin: auto;
    inline-size: 40px;
    block-size: 40px;
    border: none;
    outline: none;
    appearance: none;
    border-radius: 50%;
    background: transparent;
    color: ${ae.fg};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    cursor: pointer;
    transform: rotate(var(--a)) translateY(-108px) rotate(calc(-1 * var(--a)));
    transition: color ${e.duration.short4} ${e.easing.standard};
  }
  .tick.inner {
    transform: rotate(var(--a)) translateY(-68px) rotate(calc(-1 * var(--a)));
    font: ${e.type.bodySm};
    letter-spacing: ${e.tracking.bodySm};
  }
  .tick.active { color: ${ae.onAccent}; }
  .tick:focus-visible { outline: ${e.focus.ring}; outline-offset: 2px; }
  .ticks {
    position: absolute;
    inset: 0;
    /* A clock face is not mirrored in RTL; keep its arrow keys physical too. */
    direction: ltr;
    opacity: 0;
    pointer-events: none;
    scale: 0.85;
    transition: opacity ${e.duration.short4} ${e.easing.standard},
                scale ${e.duration.medium2} ${e.easing.emphasizedDecelerate};
  }
  .ticks.on {
    opacity: 1;
    pointer-events: auto;
    scale: 1;
  }
  .pane { display: grid; }
  .grids { display: grid; min-inline-size: 100%; }
  .grids > .grid { grid-area: 1 / 1; }
  .pane > * { grid-area: 1 / 1; }
  .pane .dial, .pane .grids {
    transition: opacity ${e.duration.medium2} ${e.easing.emphasizedDecelerate},
                scale ${e.duration.medium2} ${e.easing.emphasizedDecelerate};
  }
  .pane .dial.off, .pane .grids.off {
    opacity: 0;
    scale: 0.96;
    pointer-events: none;
  }
  .switch {
    display: flex;
    justify-content: flex-end;
    padding-block-start: ${e.space(1)};
  }

  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
`;ac("ui-time-picker",{formAssociated:!0,props:{label:"",value:"",variant:"filled",view:"clock",hourCycle:"12",minuteStep:5,locale:"",strings:null,disabled:!1,required:!1,name:"",placeholder:""},styles:[z,mc],setup(t,o){let{label:n,value:i,variant:a,view:r,hourCycle:s,minuteStep:l,locale:d,strings:c,disabled:p,required:m,name:g,placeholder:f}=t;ze(o,{name:g,value:i,disabled:p});let u=st(()=>({...fc,...c()||{}})),C=M=>u().hourValue.replace("{hour}",M),h=M=>u().minuteValue.replace("{minute}",M),D=Gt(""),B=()=>{let M=o.getAttribute("aria-label");M!=null&&(D.set(M),o.removeAttribute("aria-label"))};B();let L=typeof MutationObserver=="function"?new MutationObserver(B):null;L?.observe(o,{attributes:!0,attributeFilter:["aria-label"]});let V=null,$=Gt(!1),A=Gt(!1),v=Gt(""),S=Gt("hour"),y=Gt(i()||hr()),P=Gt(r()==="input"?"input":"clock"),q=null,w=null;an(()=>{let M=i();v.set(Un(M,d(),s())||M)});let N=st(()=>A()||v()!==""||f()!==""||$()),_=st(()=>["root",a(),N()&&"floating",$()&&"open",p()&&"disabled",n()&&"has-label"].filter(Boolean).join(" ")),H=st(()=>Xn(y())||{h:0,m:0}),j=st(()=>String(s())!=="24"),K=st(()=>{let M=H().h%12;return M===0?12:M}),J=st(()=>H().h<12?"AM":"PM"),Y=st(()=>j()?[12,1,2,3,4,5,6,7,8,9,10,11]:Array.from({length:24},(M,re)=>re)),F=st(()=>{let M=Math.max(1,l()||5),re=[];for(let me=0;me<60;me+=M)re.push(me);let ve=H().m;return re.includes(ve)||re.push(ve),re.sort((me,Xe)=>me-Xe)}),se=[12,1,2,3,4,5,6,7,8,9,10,11],be=st(()=>j()?[]:[0,13,14,15,16,17,18,19,20,21,22,23]),Me=[0,5,10,15,20,25,30,35,40,45,50,55],Ae=st(()=>P()!=="input"),Ve=st(()=>S()==="minute"?H().m*6:(j()?K():H().h)%12*30),Ce=M=>j()?M===K():M===H().h,he=(M,{close:re=!0}={})=>{M!==i()&&(i.set(M),o.emit("change",{value:M})),v.set(Un(M,d(),s())||M),re&&pe()},Ke=(M,re)=>y.set(Do(M,re)),E=M=>{let{m:re}=H(),ve;if(j()){let me=J()==="PM";ve=M===12?me?12:0:M+(me?12:0)}else ve=M;Ke(ve,re),S.set("minute")},W=M=>he(Do(H().h,M)),Q=M=>{let{h:re,m:ve}=H();M==="AM"&&re>=12&&(re-=12),M==="PM"&&re<12&&(re+=12),Ke(re,ve)},de=()=>{p()||$()||(y.set(Xn(i())?i():hr()),S.set("hour"),P.set(r()==="input"?"input":"clock"),$.set(!0))},pe=()=>$.set(!1),Ee=M=>{M?.stopPropagation(),$()?pe():de()},I=M=>{v.set(M.target.value),o.emit("input",{value:M.target.value})},ce=()=>{let M=uc(v(),d());if(M!==null)return M;let re=new Date(`1970-01-01T${v().trim()}`);return Number.isNaN(re.getTime())?null:Do(re.getHours(),re.getMinutes())},Pe=()=>{A.set(!1);let M=ce();if(M===""){i()&&he("",{close:!1});return}M?he(M,{close:!1}):v.set(Un(i(),d(),s())||i())},Ne=M=>{if(M.key==="ArrowDown"&&M.altKey)M.preventDefault(),de();else if(M.key==="F4")M.preventDefault(),Ee();else if(M.key==="Enter"){M.preventDefault();let re=ce();re!==null&&he(re)}else M.key==="Escape"&&$()&&(M.preventDefault(),pe())};o.showPicker=()=>de(),o.focus=M=>V?.focus(M),an(()=>{if(!$())return;let M=ve=>{ve.composedPath().includes(o)||he(y())},re=ve=>{ve.key==="Escape"&&pe()};return document.addEventListener("pointerdown",M),document.addEventListener("keydown",re,!0),()=>{document.removeEventListener("pointerdown",M),document.removeEventListener("keydown",re,!0)}}),an(()=>{if(!$())return;Ae(),S();let M=null,re=!1;return queueMicrotask(()=>{if(re||!$.peek())return;let ve=o.shadowRoot;if(ve)if(Ae.peek()){let me=ve.querySelector(".ticks.on");if(!me)return;let Xe=S.peek()==="hour"?"[data-hour]":"[data-minute]";M=Oe(me,{selector:Xe,orientation:"both"});let Lt=me.querySelector(".tick.active")||me.querySelector(Xe);Lt&&M.activate(Lt)}else{let me=ve.querySelector(".grid:not(.off)");if(!me)return;M=Oe(me,{selector:"[role=option]",orientation:"both"});let Xe=me.querySelector('[aria-selected="true"]')||me.querySelector("[role=option]");Xe&&M.activate(Xe)}}),()=>{re=!0,M?.destroy()}}),an(()=>{!$()&&w&&(w(),w=null)}),cc(()=>{w?.(),L?.disconnect()});let Bt=M=>{w?.(),w=Re(M,q,{placement:"bottom-start",offset:4}),queueMicrotask(()=>{if(!(!M.isConnected||!$.peek())){try{M.showPopover?.()}catch{M.removeAttribute("popover")}w?.(),w=Re(M,q,{placement:"bottom-start",offset:4})}})};return kt`
      <div class=${_}>
        <div class="field" part="field" ref=${M=>q=M}>
          ${()=>a()==="outlined"?kt`<fieldset aria-hidden="true"><legend><span>${n}${()=>m()?" *":""}</span></legend></fieldset>`:null}
          ${()=>n()?kt`<span class="label" part="label" id="field-label">${n}${()=>m()?" *":""}</span>`:null}
          <input part="input" role="combobox" .value=${v} ref=${M=>V=M}
                 placeholder=${()=>f()||null}
                 ?disabled=${p} ?required=${m}
                 aria-labelledby=${()=>n()?"field-label":null}
                 aria-label=${()=>n()?null:D()||f()||u().time}
                 aria-haspopup="dialog" aria-expanded=${()=>String($())}
                 autocomplete="off"
                 @input=${I} @focus=${()=>A.set(!0)} @blur=${Pe}
                 @keydown=${Ne}>
          <ui-icon-button icon="clock" label=${()=>$()?u().closeTimePicker:u().openTimePicker}
                          @click=${Ee}></ui-icon-button>
        </div>
        ${ee($,()=>kt`
      <div class="panel" part="panel" popover="manual" role="dialog" aria-label=${()=>n()||D()||u().chooseTime}
           ref=${Bt}>
        <div class="face">
          <button type="button" class=${()=>({digit:!0,active:S()==="hour"})}
                  aria-label=${()=>u().hours} @click=${()=>S.set("hour")}>
            ${()=>Nt(j()?K():H().h)}
          </button>
          <span class="colon" aria-hidden="true">:</span>
          <button type="button" class=${()=>({digit:!0,active:S()==="minute"})}
                  aria-label=${()=>u().minutes} @click=${()=>S.set("minute")}>
            ${()=>Nt(H().m)}
          </button>
          ${()=>j()?kt`<div class="period">
                <button type="button" class=${()=>({active:J()==="AM"})}
                        @click=${()=>Q("AM")}>${()=>u().am}</button>
                <button type="button" class=${()=>({active:J()==="PM"})}
                        @click=${()=>Q("PM")}>${()=>u().pm}</button>
              </div>`:null}
        </div>
        <div class="pane">
          <div class=${()=>`dial${Ae()?"":" off"}`} part="dial">
              <div class="hand" aria-hidden="true"
                   style=${()=>({transform:`rotate(${Ve()}deg)`})}></div>
              <div class="hub" aria-hidden="true"></div>
              <div class=${()=>`ticks${S()==="hour"?" on":""}`}>
                ${se.map(M=>kt`
                    <button type="button" class=${()=>({tick:!0,active:Ce(M)})}
                            style=${{"--a":M%12*30+"deg"}}
                            data-hour=${M}
                            aria-label=${()=>C(M)}
                            tabindex="-1"
                            @click=${()=>E(M)}>${M}</button>`)}
                ${()=>be().map(M=>kt`
                    <button type="button" class=${()=>({tick:!0,inner:!0,active:Ce(M)})}
                            style=${{"--a":M%12*30+"deg"}}
                            data-hour=${M}
                            aria-label=${()=>C(M)}
                            tabindex="-1"
                            @click=${()=>E(M)}>${Nt(M)}</button>`)}
              </div>
              <div class=${()=>`ticks${S()==="minute"?" on":""}`}>
                ${Me.map(M=>kt`
                    <button type="button" class=${()=>({tick:!0,active:M===H().m})}
                            style=${{"--a":M*6+"deg"}}
                            data-minute=${M}
                            aria-label=${()=>h(M)}
                            tabindex="-1"
                            @click=${()=>W(M)}>${Nt(M)}</button>`)}
              </div>
          </div>
          <div class=${()=>`grids${Ae()?" off":""}`}>
        <div class=${()=>`grid${S()==="hour"?"":" off"}`}
             role="listbox" aria-label=${()=>u().hours}>
          ${br(()=>Y(),M=>kt`
              <button type="button" role="option" class=${()=>({choice:!0,active:j()?M()===K():M()===H().h})}
              data-hour=${()=>M()}
              tabindex="-1"
              aria-selected=${()=>String(j()?M()===K():M()===H().h)}
              @click=${()=>E(M())}>
                <span class="layer" aria-hidden="true"></span>
                ${()=>Nt(M())}
              </button>`,M=>"h"+M)}
        </div>
        <div class=${()=>`grid${S()==="minute"?"":" off"}`}
             role="listbox" aria-label=${()=>u().minutes}>
          ${br(()=>F(),M=>kt`
              <button type="button" role="option" class=${()=>({choice:!0,active:M()===H().m})}
              data-minute=${()=>M()}
              tabindex="-1"
              aria-selected=${()=>String(M()===H().m)}
              @click=${()=>W(M())}>
                <span class="layer" aria-hidden="true"></span>
                ${()=>Nt(M())}
              </button>`,M=>"m"+M)}
        </div>
          </div>
        </div>
        <div class="switch">
          <ui-icon-button
            icon=${()=>Ae()?"keyboard":"clock"}
            label=${()=>Ae()?u().switchToInput:u().switchToClock}
            @click=${M=>{M.stopPropagation(),P.set(Ae()?"input":"clock")}}></ui-icon-button>
        </div>
      </div>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short4",onEntered:()=>o.emit("open",null,Se),onExited:()=>o.emit("close",null,Se)})}
      </div>`}});import{define as gc,html as Jt,css as bc,vars as hc,computed as Ho,signal as $c}from"../core/alacris.js";var Te=hc("ui-search",{bg:e.color.surfaceContainerHigh,bgActive:e.color.surfaceContainerHigh,fg:e.color.onSurface,placeholderFg:e.color.onSurfaceVariant,radius:e.radius.xl,font:e.type.bodyLg,height:"56px",panelBg:e.color.surfaceContainerHigh,panelRadius:e.radius.xl,divider:e.color.outlineVariant}),vc=bc`
  :host { display: block; position: relative; inline-size: min(100%, 720px); }
  .shell {
    position: relative;
    overflow: hidden;
    border-radius: ${Te.radius};
    background: ${Te.bg};
    box-shadow: none;
    transition: box-shadow ${e.duration.short4} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .shell:focus-within:not(.open) {
    background: ${Te.bgActive};
  }
  .shell.open {
    overflow: visible;
    z-index: ${e.z.popup};
    background: ${Te.panelBg};
    border-start-start-radius: ${Te.panelRadius};
    border-start-end-radius: ${Te.panelRadius};
    border-end-start-radius: 0;
    border-end-end-radius: 0;
    box-shadow: ${e.elevation[2]};
  }
  .bar {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    gap: ${e.space(2)};
    min-block-size: calc(${Te.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${e.space(2)};
    border-radius: inherit;
    background: transparent;
    color: ${Te.fg};
    font: ${Te.font};
    letter-spacing: ${e.tracking.bodyLg};
    cursor: text;
    --ui-icon-size: 1.5rem;
  }
  .bar::before {
    content: '';
    position: absolute; inset: 0;
    border-radius: inherit;
    background: ${e.color.onSurface};
    opacity: 0;
    pointer-events: none;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .bar:hover:not(:focus-within)::before { opacity: ${e.state.hover}; }
  .shell.open .bar::before { opacity: 0; }
  .lead { color: ${Te.placeholderFg}; display: grid; place-items: center; }
  .leads {
    position: relative;
    display: grid;
    place-items: center;
    /* Cap at 48px for the 56px bar; shrink with --ui-search-height so a
       compact field in an app bar can match the 40px icon buttons. */
    inline-size: min(48px, ${Te.height});
    block-size: min(48px, ${Te.height});
  }
  .leads > * { grid-area: 1 / 1; }
  .lead-slot {
    display: grid;
    place-items: center;
    transform-origin: center center;
    transition: opacity ${e.duration.short3} ${e.easing.standard},
                transform ${e.duration.short4} ${e.easing.emphasized};
  }
  .lead-search {
    opacity: 1;
    transform: rotate(0deg) scale(1);
  }
  .lead-search.off {
    opacity: 0;
    transform: rotate(-90deg) scale(0.6);
    pointer-events: none;
  }
  .lead-back {
    opacity: 1;
    transform: rotate(0deg) scale(1);
  }
  .lead-back.off {
    opacity: 0;
    transform: rotate(90deg) scale(0.6);
    pointer-events: none;
  }
  input {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    background: transparent;
    font: inherit;
    letter-spacing: inherit;
    color: inherit;
    padding: 0;
  }
  input::placeholder { color: ${Te.placeholderFg}; }
  .panel {
    position: absolute;
    inset-inline: 0;
    inset-block-start: 100%;
    z-index: 1;
    padding-block: ${e.space(2)};
    background: ${Te.panelBg};
    overflow-y: auto;
    overflow-x: hidden;
    box-sizing: border-box;
    max-block-size: min(70vh, 360px);
    max-block-size: min(70dvh, 360px);
    border-block-start: 1px solid ${Te.divider};
    border-end-start-radius: ${Te.panelRadius};
    border-end-end-radius: ${Te.panelRadius};
    box-shadow: ${e.elevation[2]};
  }
  .disabled { opacity: ${e.state.disabledContent}; pointer-events: none; }
`;gc("ui-search",{formAssociated:!0,props:{label:"Search",value:"",placeholder:"",presentation:"bar",open:!1,disabled:!1,name:""},styles:[z,vc],setup({label:t,value:o,placeholder:n,presentation:i,open:a,disabled:r,name:s},l){ze(l,{name:s,value:o,disabled:r});let d=$c(!1),c;l.focus=w=>c?.focus(w);let p=!1,m=Ho(()=>n()||t()||"Search"),g=Ho(()=>i()==="view"),f=()=>[...l.children].some(w=>!w.slot),u=Ho(()=>a()&&(g()||f())),C=Ho(()=>(o()??"")!==""&&!r()),h=Ho(()=>["shell",g()?"view":"bar-mode",a()&&"open",r()&&"disabled"].filter(Boolean).join(" ")),D=()=>(o()??"")!=="",B=()=>{r()||a()||(g()||f())&&a.set(!0)},L=()=>{a()&&a.set(!1)},V=w=>{w.stopPropagation(),o.set(w.target.value),l.emit("input",{value:o()}),D()?B():L()},$=w=>{w?.stopPropagation(),l.emit("change",{value:o()})},A=w=>{w.key==="Enter"&&l.emit("submit",{value:o()})},v=w=>{w?.stopPropagation(),o.set(""),l.emit("clear"),l.emit("input",{value:""}),L(),p=!0,c?.focus(),queueMicrotask(()=>{p=!1})},S=()=>{p||B()},y=w=>{let N=w.relatedTarget;N&&(l.contains(N)||l.shadowRoot?.contains(N))||D()||L()},P=w=>{A(w),w.key==="Escape"&&a()&&(w.preventDefault(),L())},q=()=>Jt`
      <div class="panel" part="panel" role="list" id="suggestions"
           aria-label=${()=>t()||"Suggestions"}>
        <slot></slot>
      </div>`;return Jt`
      <div class=${h} @focusout=${y}>
        <div class=${()=>`bar${r()?" disabled":""}`} part="bar"
             @click=${()=>c?.focus()}>
          ${()=>g()?Jt`<span class="leads">
                <span class=${()=>`lead-slot lead-search${a()?" off":""}`}>
                  <slot name="leading" ref=${w=>w.addEventListener("slotchange",()=>d.set(w.assignedElements().length>0))}></slot>
                  ${()=>d()?null:Jt`<ui-icon name="search"></ui-icon>`}
                </span>
                <span class=${()=>`lead-slot lead-back${a()?"":" off"}`}>
                  <ui-icon-button icon="arrow-back" label="Back"
                    @click=${w=>{w.stopPropagation(),L()}}></ui-icon-button>
                </span>
              </span>`:Jt`<span class="lead">
                <slot name="leading" ref=${w=>w.addEventListener("slotchange",()=>d.set(w.assignedElements().length>0))}></slot>
                ${()=>d()?null:Jt`<ui-icon name="search"></ui-icon>`}
              </span>`}
          <input part="input" ref=${w=>c=w}
                 .value=${()=>o()??""}
                 placeholder=${m}
                 role="combobox"
                 aria-label=${()=>t()||"Search"}
                 aria-expanded=${()=>String(a())}
                 aria-controls=${()=>u()?"suggestions":null}
                 aria-autocomplete="list"
                 aria-haspopup=${()=>g()?"dialog":f()?"listbox":null}
                 ?disabled=${r}
                 @input=${V} @change=${$} @keydown=${P}
                 @focus=${S}>
          ${ee(C,()=>Jt`<ui-icon-button icon="close" label="Clear" @click=${v}></ui-icon-button>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short2",exitDuration:"short2",enterEasing:"emphasizedDecelerate",exitEasing:"emphasizedAccelerate"})}
          <slot name="trailing"></slot>
        </div>
        ${ee(u,q,{enter:O.expandDown,exit:O.collapseUp,enterDuration:"medium2",enterEasing:"emphasizedDecelerate",exitDuration:"short4",exitEasing:"emphasizedAccelerate",onEntered:()=>l.emit("open",null,Se),onExited:()=>l.emit("close",null,Se)})}
      </div>`}});import{define as Mc,html as go,css as Cc,vars as Lc,computed as Wt,signal as jt,effect as xr,each as Vc,onCleanup as kr}from"../core/alacris.js";import{define as yc,html as sn,css as xc,vars as kc,effect as yr,onCleanup as wc,signal as zc}from"../core/alacris.js";var Dt=kc("ui-tooltip",{bg:e.color.inverseSurface,fg:e.color.inverseOnSurface,font:e.type.labelSm,radius:e.radius.xs,maxWidth:"200px",richBg:e.color.surfaceContainer,richFg:e.color.onSurfaceVariant,richRadius:e.radius.md,richMaxWidth:"320px"}),Sc=xc`
  :host { display: inline-block; }
  .panel {
    position: fixed;
    /* Physical on purpose: util/position.js writes viewport left/top. A
       logical inset would become right: 0 in RTL and pin the panel there. */
    left: 0;
    top: 0;
    z-index: ${e.z.tooltip};
    inline-size: max-content;
  }
  .plain {
    background: ${Dt.bg};
    color: ${Dt.fg};
    font: ${Dt.font};
    letter-spacing: ${e.tracking.labelSm};
    border-radius: ${Dt.radius};
    padding: ${e.space(1)} ${e.space(2)};
    max-inline-size: ${Dt.maxWidth};
    pointer-events: none;
  }
  .rich {
    background: ${Dt.richBg};
    color: ${Dt.richFg};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    border-radius: ${Dt.richRadius};
    box-shadow: ${e.elevation[2]};
    padding: ${e.space(3)};
    max-inline-size: ${Dt.richMaxWidth};
  }
`;yc("ui-tooltip",{props:{text:"",position:"top",delay:500,rich:!1},styles:[z,Sc],setup({text:t,position:o,delay:n,rich:i},a){let r=zc(!1),s=0,l=null,d=()=>r.set(!0),c=()=>{clearTimeout(s),s=0,r.set(!1)};a.addEventListener("pointerenter",()=>{clearTimeout(s);let g=Math.max(0,n());g?s=setTimeout(d,g):d()}),a.addEventListener("pointerleave",c),a.addEventListener("focusin",d),a.addEventListener("focusout",c),yr(()=>{if(!r())return;let g=f=>{f.key==="Escape"&&c()};return document.addEventListener("keydown",g,!0),()=>document.removeEventListener("keydown",g,!0)}),yr(()=>{r()||(l?.(),l=null)}),wc(()=>{clearTimeout(s),l?.(),l=null});let p=g=>{l?.(),l=Re(g,a,{placement:`${o()}-center`,offset:8})};return sn`
      <slot></slot>
      ${ee(r,()=>sn`
      <div part="panel" role="tooltip"
           class=${()=>`panel ${i()?"rich":"plain"}`}
           ref=${p}>
        ${()=>i()?sn`<slot name="content"></slot>`:sn`${t}`}
      </div>`,{enter:O.fadeIn,exit:O.fadeOut,enterDuration:"short2",exitDuration:"short2"})}`}});var De=Lc("ui-chat-composer",{bg:e.color.surfaceContainerHigh,fg:e.color.onSurface,placeholderFg:e.color.onSurfaceVariant,radius:e.radius.xl,elevation:e.elevation[1],padding:e.space(2),gap:e.space(1),font:e.type.bodyLg,tracking:e.tracking.bodyLg,focusColor:e.color.primary,dropBg:e.color.secondaryContainer,chipBg:e.color.surfaceContainerLowest,chipBorder:e.color.outlineVariant,chipRadius:e.radius.md,counterFg:e.color.onSurfaceVariant,captionFg:e.color.onSurfaceVariant,captionFont:e.type.bodySm}),Ec=560,Ac=Cc`
  :host { display: block; }
  .surface {
    display: grid;
    grid-template-columns: auto minmax(0, 1fr) auto auto auto auto;
    grid-template-areas:
      "files files files files files files"
      "lead input picker trail count send";
    align-items: end;
    column-gap: ${De.gap};
    padding: ${De.padding};
    border-radius: ${De.radius};
    background: ${De.bg};
    color: ${De.fg};
    box-shadow: ${De.elevation};
    outline: 2px solid transparent;
    outline-offset: -2px;
    transition: outline-color ${e.duration.short2} ${e.easing.standard},
                background-color ${e.duration.short2} ${e.easing.standard};
  }
  .stacked .surface {
    grid-template-areas:
      "files files files files files files"
      "input input input input input input"
      "lead . picker trail count send";
  }
  .focused .surface { outline-color: ${De.focusColor}; }
  .dropping .surface {
    outline: 2px dashed ${De.focusColor};
    background: ${De.dropBg};
  }
  .disabled textarea { opacity: ${e.state.disabledContent}; }

  .lead { grid-area: lead; display: flex; align-items: center; }
  .picker { grid-area: picker; display: flex; align-items: center; min-inline-size: 0; }
  .trail { grid-area: trail; display: flex; align-items: center; gap: ${De.gap}; }
  .send { grid-area: send; display: flex; align-items: center; }
  .compact .picker { display: none; }
  .lead:not(.has), .picker:not(.has), .trail:not(.has) { display: none; }

  .input {
    grid-area: input;
    display: flex;
    min-inline-size: 0;
  }
  textarea {
    flex: 1;
    min-inline-size: 0;
    margin: 0;
    border: none;
    outline: none;
    appearance: none;
    resize: none;
    background: transparent;
    color: inherit;
    font: ${De.font};
    letter-spacing: ${De.tracking};
    /* One line high at rest, as tall as a 40px button beside it. */
    padding: ${e.space(2)} ${e.space(2)};
    field-sizing: content;
    min-block-size: calc(1lh + 2 * ${e.space(2)});
    max-block-size: calc(var(--_rows, 8) * 1lh + 2 * ${e.space(2)});
    overflow-y: auto;
    scrollbar-width: thin;
  }
  .stacked textarea { padding-block-end: 0; min-block-size: calc(1lh + ${e.space(2)}); max-block-size: calc(var(--_rows, 8) * 1lh + ${e.space(2)}); }
  textarea::placeholder { color: ${De.placeholderFg}; opacity: 1; }
  textarea:disabled { cursor: default; }

  .attachments {
    grid-area: files;
    display: flex;
    flex-wrap: wrap;
    gap: ${e.space(2)};
    margin: 0;
    padding: ${e.space(1)} ${e.space(1)} ${e.space(2)};
    list-style: none;
  }
  .attachment {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(2)};
    max-inline-size: 100%;
    block-size: 48px;
    padding-inline: ${e.space(1)} 0;
    border: 1px solid ${De.chipBorder};
    border-radius: ${De.chipRadius};
    background: ${De.chipBg};
    font: ${e.type.labelLg};
    letter-spacing: ${e.tracking.labelLg};
    --ui-icon-size: 1.25rem;
    --ui-icon-button-size: 40px;
  }
  .thumb {
    flex: none;
    inline-size: 36px;
    block-size: 36px;
    border-radius: ${e.radius.sm};
    object-fit: cover;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: ${e.color.surfaceContainerHighest};
    color: ${e.color.onSurfaceVariant};
  }
  .name {
    min-inline-size: 0;
    max-inline-size: 12rem;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .count {
    grid-area: count;
    align-self: center;
    padding-inline: ${e.space(2)};
    font: ${e.type.labelSm};
    letter-spacing: ${e.tracking.labelSm};
    color: ${De.counterFg};
    font-variant-numeric: tabular-nums;
    white-space: nowrap;
  }
  .count.over { color: ${e.color.error}; }

  .caption {
    display: block;
    padding: ${e.space(2)} ${e.space(4)} 0;
    text-align: center;
    font: ${De.captionFont};
    letter-spacing: ${e.tracking.bodySm};
    color: ${De.captionFg};
  }
  .caption[hidden] { display: none; }
`,Fc=()=>{try{return!!globalThis.CSS?.supports?.("field-sizing","content")}catch{return!1}},Dc=t=>[...t.dataTransfer?.types??[]].includes("Files");Mc("ui-chat-composer",{props:{value:"",label:"",placeholder:"",disabled:!1,busy:!1,maxlength:0,maxRows:8,submit:"enter",layout:"auto",compactWidth:300,allowFiles:!1,attachments:[],caption:"",sendLabel:"Send",stopLabel:"Stop",addLabel:"Add",removeLabel:"Remove",attachmentsLabel:"Attachments"},styles:[z,Ac],setup(t,o){let{value:n,label:i,placeholder:a,disabled:r,busy:s,maxlength:l,maxRows:d,submit:c,layout:p,compactWidth:m,allowFiles:g,attachments:f,caption:u,sendLabel:C,stopLabel:h,addLabel:D,removeLabel:B,attachmentsLabel:L}=t,V=null,$=null;o.focus=I=>V?.focus(I);let A=jt(!1),v=jt(!1),S=jt(0),y={lead:jt(!1),menu:jt(!1),picker:jt(!1),trail:jt(!1),caption:jt(!1)},P=I=>ce=>{let Pe=()=>y[I].set(ce.assignedElements({flatten:!0}).length>0);ce.addEventListener("slotchange",Pe),Pe()},q=Wt(()=>Array.isArray(f())?f():[]),w=Wt(()=>{let I=p();return I==="inline"||I==="stacked"?I:S()&&S()<Ec?"stacked":S()?"inline":"stacked"}),N=Wt(()=>S()>0&&S()<Number(m())),_=Wt(()=>["root",w(),N()&&"compact",A()&&"focused",v()&&"dropping",r()&&"disabled"].filter(Boolean).join(" "));if(typeof ResizeObserver=="function"){let I=new ResizeObserver(([ce])=>S.set(Math.round(ce.contentRect.width)));I.observe(o),kr(()=>I.disconnect())}let H="stacked:false";xr(()=>{let I=`${w()}:${N()}`;o.dataset.layout=w(),o.toggleAttribute("data-compact",N()),I!==H&&(H=I,o.emit("layoutchange",{layout:w(),compact:N()}))});let j=Fc(),K=()=>{if(j||!V)return;let I=getComputedStyle(V),ce=parseFloat(I.lineHeight);if(!ce)return;let Pe=parseFloat(I.paddingTop)+parseFloat(I.paddingBottom);V.style.blockSize="auto";let Ne=ce*Math.max(1,Number(d())||8)+Pe;V.style.blockSize=`${Math.min(V.scrollHeight,Ne)}px`};xr(()=>{n(),d(),w(),queueMicrotask(K)});let J=Wt(()=>!r()&&(n().trim()!==""||q().length>0)),Y=()=>{s()||!J()||!o.emit("send",{value:n(),attachments:q()},{cancelable:!0})||(n.set(""),o.emit("input",{value:""}))},F=()=>o.emit("stop"),se=!1,be=I=>{I.type==="input"&&I.stopPropagation(),!se&&(n.set(I.target.value),o.emit("input",{value:n()}))},Me=I=>{if(I.key!=="Enter"||se||I.isComposing||I.keyCode===229)return;let ce=I.metaKey||I.ctrlKey,Pe=c();(Pe==="enter"?!I.shiftKey&&!I.altKey:Pe==="mod-enter"&&ce)&&(I.preventDefault(),Y())},Ae=I=>{let ce=[...I.clipboardData?.files??[]];!g()||!ce.length||r()||(I.preventDefault(),o.emit("files",{files:ce,source:"paste"}))},Ve=I=>{!g()||r()||!Dc(I)||(I.preventDefault(),I.dataTransfer&&(I.dataTransfer.dropEffect="copy"),v.set(!0))},Ce=I=>{$?.contains(I.relatedTarget)||v.set(!1)},he=I=>{let ce=I.composedPath()[0];r()||!(ce instanceof Element)||(ce===$||ce.matches(".input, .lead, .picker, .trail, .send, .attachments"))&&V?.focus()},Ke=I=>{if(!v())return;I.preventDefault(),v.set(!1);let ce=[...I.dataTransfer?.files??[]];ce.length&&o.emit("files",{files:ce,source:"drop"})},E=I=>{I.stopPropagation(),o.emit("select",{value:I.detail?.value});let ce=o.shadowRoot?.querySelector("ui-menu.add");ce&&(ce.open=!1)};o.addEventListener("ui-menu-select",E),kr(()=>o.removeEventListener("ui-menu-select",E));let W=I=>{try{return new Intl.NumberFormat(document.documentElement.lang||void 0).format(I)}catch{return String(I)}},Q=Wt(()=>l()>0&&n().length>=Math.floor(l()*.9)),de=Wt(()=>Q()?`${W(n().length)} / ${W(l())}`:""),pe=I=>go`
      <li class="attachment" part="attachment">
        ${()=>I().thumbnail?go`<img class="thumb" alt="" src=${()=>I().thumbnail}>`:go`<span class="thumb" aria-hidden="true"><ui-icon name=${()=>I().icon||"description"}></ui-icon></span>`}
        <span class="name" title=${()=>I().name}>${()=>I().name}</span>
        <ui-tooltip text=${()=>`${B()} ${I().name}`}>
          <ui-icon-button icon="close" label=${()=>`${B()} ${I().name}`} ?disabled=${r}
                          @click=${()=>o.emit("remove",{id:I().id})}></ui-icon-button>
        </ui-tooltip>
      </li>`,Ee=Wt(()=>q().length>0);return go`
      <div class=${_}>
        <div class="surface" part="surface" ref=${I=>$=I} @click=${he}
             @dragenter=${Ve} @dragover=${Ve} @dragleave=${Ce} @drop=${Ke}>
          ${()=>Ee()?go`<ul class="attachments" part="attachments" aria-label=${L}>
                ${Vc(q,pe,I=>I.id)}
              </ul>`:null}
          <span class=${()=>`lead${y.lead()||y.menu()?" has":""}`}>
            <slot name="leading" ref=${I=>{I.addEventListener("slotchange",()=>y.lead.set(I.assignedElements().length>0)),y.lead.set(I.assignedElements().length>0)}}>
              <ui-menu class="add" placement="top-start" ?hidden=${()=>!y.menu()}>
                <ui-tooltip slot="anchor" text=${D}>
                  <ui-icon-button icon="add" label=${D} ?disabled=${r}></ui-icon-button>
                </ui-tooltip>
                <slot name="menu" ref=${P("menu")}></slot>
              </ui-menu>
            </slot>
          </span>
          <span class="input" style=${()=>({"--_rows":String(Math.max(1,Number(d())||8))})}>
            <textarea part="input" rows="1" ref=${I=>V=I}
                      .value=${n}
                      aria-label=${()=>i()||a()||null}
                      placeholder=${()=>a()||null}
                      maxlength=${()=>l()>0?l():null}
                      enterkeyhint=${()=>c()==="none"?null:"send"}
                      ?disabled=${r}
                      @compositionstart=${()=>{se=!0}}
                      @compositionend=${I=>{se=!1,be(I)}}
                      @input=${be} @keydown=${Me} @paste=${Ae}
                      @focus=${()=>A.set(!0)} @blur=${()=>A.set(!1)}></textarea>
          </span>
          <span class=${()=>`picker${y.picker()?" has":""}`}><slot name="picker" ref=${P("picker")}></slot></span>
          <span class=${()=>`trail${y.trail()?" has":""}`}><slot name="trailing" ref=${P("trail")}></slot></span>
          ${()=>de()?go`<span class=${()=>`count${n().length>=l()?" over":""}`} part="counter">${de}</span>`:null}
          <span class="send">
            <ui-tooltip text=${()=>s()?h():C()}>
              <ui-icon-button part="send" variant="filled"
                              icon=${()=>s()?"stop":"arrow-upward"}
                              label=${()=>s()?h():C()}
                              data-action=${()=>s()?"stop":"send"}
                              ?disabled=${()=>s()?r():!J()}
                              @click=${()=>s()?F():Y()}></ui-icon-button>
            </ui-tooltip>
          </span>
        </div>
        <div class="caption" part="caption" ?hidden=${()=>!u()&&!y.caption()}>
          <slot name="caption" ref=${P("caption")}>${u}</slot>
        </div>
      </div>`}});import{define as Hc,html as Bo,css as Bc,vars as Pc,computed as Rc,effect as Yn,signal as Tc}from"../core/alacris.js";var Qt=Pc("ui-avatar",{size:"40px",bg:e.color.primaryContainer,fg:e.color.onPrimaryContainer,radius:e.radius.full}),Ic=Bc`
  :host {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: none;
    inline-size: ${Qt.size};
    block-size: ${Qt.size};
    border-radius: ${Qt.radius};
    background: ${Qt.bg};
    color: ${Qt.fg};
    overflow: hidden;
    vertical-align: middle;
    user-select: none;
    /* em-based scaling: initials are 1em of this. */
    font-size: calc(${Qt.size} * 0.4);
    --ui-icon-size: calc(${Qt.size} * 0.6);
  }
  img {
    inline-size: 100%;
    block-size: 100%;
    object-fit: cover;
    display: block;
  }
  .initials {
    font: ${e.type.titleMd};
    font-size: 1em;
    letter-spacing: normal;
    line-height: 1;
  }
`;Hc("ui-avatar",{props:{src:"",name:"",icon:"",size:"",label:""},styles:[z,Ic],setup({src:t,name:o,icon:n,size:i,label:a},r){let s=Tc(!1);Yn(()=>{t(),s.set(!1)});let l=Rc(()=>{let d=o().trim().split(/\s+/).filter(Boolean);if(!d.length)return"";let c=d[0][0],p=d.length>1?d[d.length-1][0]:"";return(c+p).toUpperCase()});return Yn(()=>{let d=a()||o();d?(r.setAttribute("role","img"),r.setAttribute("aria-label",d),r.removeAttribute("aria-hidden")):(r.removeAttribute("role"),r.removeAttribute("aria-label"),r.setAttribute("aria-hidden","true"))}),Yn(()=>{i()?r.style.setProperty("--ui-avatar-size",i()):r.style.removeProperty("--ui-avatar-size")}),Bo`${()=>t()&&!s()?Bo`<img src=${t} alt="" @error=${()=>s.set(!0)}>`:l()?Bo`<span class="initials" aria-hidden="true">${l}</span>`:n()?Bo`<ui-icon name=${n}></ui-icon>`:Bo`<slot></slot>`}`}});import{define as Oc,html as wr,css as qc,vars as Nc,computed as zr}from"../core/alacris.js";var wt=Nc("ui-badge",{bg:e.color.error,fg:e.color.onError,size:"16px",dotSize:"8px",font:e.type.labelSm,tracking:e.tracking.labelSm}),Wc=qc`
  :host {
    position: relative;
    display: inline-flex;
    vertical-align: middle;
  }
  .badge {
    position: absolute;
    inset-block-start: 0;
    inset-inline-end: 0;
    transform: translate(50%, -50%);
    z-index: 1;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-block-size: ${wt.size};
    min-inline-size: ${wt.size};
    padding-inline: ${e.space(1)};
    border-radius: ${e.radius.full};
    background: ${wt.bg};
    color: ${wt.fg};
    font: ${wt.font};
    letter-spacing: ${wt.tracking};
    line-height: 1;
    pointer-events: none;
    white-space: nowrap;
  }
  .badge.dot {
    min-block-size: ${wt.dotSize};
    min-inline-size: ${wt.dotSize};
    block-size: ${wt.dotSize};
    inline-size: ${wt.dotSize};
    padding: 0;
  }
`;Oc("ui-badge",{props:{value:0,max:99,dot:!1,show:!0,label:""},styles:[z,Wc],setup({value:t,max:o,dot:n,show:i,label:a}){let r=zr(()=>i()&&(n()||t()>0)),s=zr(()=>n()?"":t()>o()?`${o()}+`:String(t()));return wr`
      <slot></slot>
      ${ee(r,()=>wr`
      <span part="badge"
            class=${()=>`badge${n()?" dot":""}`}
            aria-label=${()=>a()||null}
            aria-hidden=${()=>a()?null:"true"}>${s}</span>`,{enter:O.scaleIn,exit:O.scaleOut,enterDuration:"short4",exitDuration:"short2"})}`}});import{define as jc,html as _c,css as Uc,vars as Kc,effect as Gn}from"../core/alacris.js";var Jn=Kc("ui-divider",{color:e.color.outlineVariant,thickness:"1px"}),Xc=Uc`
  :host {
    display: block;
    flex: none;
    align-self: stretch;
    background: ${Jn.color};
    block-size: ${Jn.thickness};
    margin: 0;
  }
  :host([inset]) { margin-inline-start: ${e.space(4)}; }
  :host([middle]) { margin-inline: ${e.space(4)}; }
  :host([orientation="vertical"]) {
    inline-size: ${Jn.thickness};
    block-size: auto;
    min-block-size: 1em;
    margin-inline: 0;
  }
  :host([orientation="vertical"][inset]) { margin-inline: 0; margin-block-start: ${e.space(4)}; }
  :host([orientation="vertical"][middle]) { margin-inline: 0; margin-block: ${e.space(4)}; }
`;jc("ui-divider",{props:{orientation:"horizontal",inset:!1,middle:!1},styles:[z,Xc],setup({orientation:t,inset:o,middle:n},i){return i.setAttribute("role","separator"),Gn(()=>{i.setAttribute("orientation",t()),i.setAttribute("aria-orientation",t())}),Gn(()=>i.toggleAttribute("inset",o())),Gn(()=>i.toggleAttribute("middle",n())),_c``}});import{define as Yc,html as Gc,css as Jc,vars as Qc,effect as Zc}from"../core/alacris.js";var Sr=Qc("ui-list",{bg:"transparent",padBlock:e.space(2)});Yc("ui-list",{props:{label:""},styles:[z,Jc`
    :host {
      display: block;
      background: ${Sr.bg};
      padding-block: ${Sr.padBlock};
    }
  `],setup({label:t},o){return o.setAttribute("role","list"),Zc(()=>{t()?o.setAttribute("aria-label",t()):o.removeAttribute("aria-label")}),Gc`<slot></slot>`}});import{define as ed,html as ln,css as td,vars as od,computed as Qn,signal as nd}from"../core/alacris.js";var lt=od("ui-list-item",{height:"56px",twoLineHeight:"72px",padInline:e.space(4),gap:e.space(4),headlineFg:e.color.onSurface,headlineFont:e.type.bodyLg,supportingFg:e.color.onSurfaceVariant,supportingFont:e.type.bodyMd,trailingFg:e.color.onSurfaceVariant,trailingFont:e.type.labelSm,selectedBg:e.color.secondaryContainer,selectedFg:e.color.onSecondaryContainer}),id=td`
  :host { display: block; }
  .control {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    gap: ${lt.gap};
    min-block-size: calc(${lt.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${lt.padInline};
    padding-block: ${e.space(2)};
    color: ${lt.headlineFg};
    text-decoration: none;
    background: transparent;
    border: none;
    inline-size: 100%;
    text-align: start;
  }
  .two-line { min-block-size: calc(${lt.twoLineHeight} + var(--ui-density, 0) * 4px); }
  ${X(".interactive")}
  .interactive { cursor: pointer; user-select: none; }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0; pointer-events: none;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .interactive:hover .layer { opacity: ${e.state.hover}; }
  .interactive:focus-visible .layer { opacity: ${e.state.focus}; }
  .interactive:active .layer { opacity: ${e.state.pressed}; }
  .selected { background: ${lt.selectedBg}; color: ${lt.selectedFg}; }

  .text {
    display: flex;
    flex-direction: column;
    flex: 1;
    min-inline-size: 0;
    gap: calc(${e.space(1)} / 2);
  }
  .headline {
    font: ${lt.headlineFont};
    letter-spacing: ${e.tracking.bodyLg};
  }
  .supporting {
    font: ${lt.supportingFont};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${lt.supportingFg};
  }
  .control:not(.two-line) .supporting { display: none; }
  .trailing {
    display: inline-flex;
    align-items: center;
    flex: none;
    font: ${lt.trailingFont};
    letter-spacing: ${e.tracking.labelSm};
    color: ${lt.trailingFg};
  }
  .disabled {
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .disabled .supporting, .disabled .trailing { color: inherit; }
`;ed("ui-list-item",{props:{headline:"",supporting:"",interactive:!1,href:"",selected:!1,disabled:!1},styles:[z,id],setup({headline:t,supporting:o,interactive:n,href:i,selected:a,disabled:r},s){s.setAttribute("role","listitem");let l=nd(!1),d=Qn(()=>!!o()||l()),c=Qn(()=>!!i()||n()),p=Qn(()=>"control"+(c()?" interactive":"")+(a()?" selected":"")+(d()?" two-line":"")+(r()?" disabled":"")),m=h=>h.addEventListener("slotchange",()=>l.set(h.assignedNodes().length>0)),g=h=>{!i()&&n()&&!r()&&(h.key==="Enter"||h.key===" ")&&(h.preventDefault(),(h.target.closest?.(".control")??h.target).click())},f=h=>{r()&&(h.preventDefault(),h.stopPropagation())},u=ln`
      <span class="layer" aria-hidden="true"></span>
      <slot name="leading"></slot>
      <span class="text">
        <span class="headline">${t}<slot></slot></span>
        <span class="supporting">${o}<slot name="supporting" ref=${m}></slot></span>
      </span>
      <span class="trailing"><slot name="trailing"></slot></span>`,C=()=>r()||!c();return ln`${()=>i()?ln`<a part="control" class=${p} href=${i}
                  aria-disabled=${()=>r()?"true":null}
                  tabindex=${()=>r()?"-1":null}
                  @click=${f}
                  ref=${h=>G(h,{disabled:C})}>${u}</a>`:ln`<div part="control" class=${p}
                  role=${()=>n()?"button":null}
                  tabindex=${()=>n()&&!r()?"0":null}
                  aria-disabled=${()=>n()&&r()?"true":null}
                  aria-current=${()=>a()?"true":null}
                  @click=${f} @keydown=${g}
                  ref=${h=>G(h,{disabled:C})}>${u}</div>`}`}});import{define as rd,html as ad,css as sd,vars as ld,effect as cd,onCleanup as dd,signal as Mr}from"../core/alacris.js";var Po=ld("ui-swipe-row",{bg:e.color.surface,actionStartBg:e.color.primaryContainer,actionStartFg:e.color.onPrimaryContainer,actionEndBg:e.color.errorContainer,actionEndFg:e.color.onErrorContainer}),pd=sd`
  :host { display: block; overflow: hidden; isolation: isolate; }
  .container {
    position: relative;
    inline-size: 100%;
    overflow: hidden;
    user-select: none;
    touch-action: pan-y;
  }
  .actions {
    position: absolute;
    inset-block: 0;
    display: flex;
    align-items: center;
    z-index: 0;
  }
  .actions.start {
    inset-inline-start: 0;
    background: ${Po.actionStartBg};
    color: ${Po.actionStartFg};
  }
  .actions.end {
    inset-inline-end: 0;
    background: ${Po.actionEndBg};
    color: ${Po.actionEndFg};
  }
  .actions:not(.has) { display: none; }
  .content {
    position: relative;
    z-index: 1;
    background: ${Po.bg};
    inline-size: 100%;
    touch-action: pan-y;
  }
  .disabled .content, .disabled .container { touch-action: auto; }
`;rd("ui-swipe-row",{props:{open:"",disabled:!1,threshold:.4,fullSwipe:!1},styles:[z,pd],setup({open:t,disabled:o,threshold:n,fullSwipe:i},a){let r=null,s=null,l=null,d=null,c=null,p="",m=0,g=Mr(!1),f=Mr(!1),u=()=>je(a)?-1:1,C=()=>l?.offsetWidth||0,h=()=>d?.offsetWidth||0,D=(v,S=200,y="emphasizedDecelerate")=>{if(!s)return Promise.resolve();let P=s.style.transform||"translateX(0px)",q=`translateX(${v*u()}px)`,w=ie(s,[{transform:P},{transform:q}],{duration:S,easing:y});return w.finished.then(()=>{try{w.cancel()}catch{}s&&(s.style.transform=q)})},B=(v,S=!0)=>{if(p=v,v==="end"&&f.peek()){let y=h();D(-y),S&&a.emit("open",{side:"end"})}else if(v==="start"&&g.peek()){let y=C();D(y),S&&a.emit("open",{side:"start"})}else p="",D(0),S&&a.emit("close")};cd(()=>{let v=t();v!==p&&B(v,!1)});let L=v=>{p&&!a.contains(v.target)&&B("")};document.addEventListener("click",L),dd(()=>{document.removeEventListener("click",L),c?.destroy()});let V=v=>{p!==""&&(v.preventDefault(),v.stopPropagation(),B(""))},$=(v,S)=>{let y=()=>S(v.assignedElements().length>0);v.addEventListener("slotchange",y),y()};return ad`
      <div class=${()=>`container${o()?" disabled":""}`} part="container"
           ref=${v=>{r=v}}>
        <div class=${()=>`actions start${g()?" has":""}`} part="start-actions"
             ref=${v=>{l=v}}>
          <slot name="start" ref=${v=>$(v,g.set)}></slot>
        </div>
        <div class=${()=>`actions end${f()?" has":""}`} part="end-actions"
             ref=${v=>{d=v}}>
          <slot name="end" ref=${v=>$(v,f.set)}></slot>
        </div>
        <div class="content" part="content"
             ref=${v=>{s=v,c?.destroy(),c=At(v,{axis:"x",threshold:8,filter(S){return!o()},onStart(){v.getAnimations?.()?.forEach(S=>S.cancel()),p==="end"?m=-h():p==="start"?m=C():m=0,v.style.transition="none"},onMove({dx:S}){let y=m+S*u(),P=C(),q=h(),w=y;y>0?g.peek()?y>P&&!i()&&(w=P+Ge(y-P,.25)):w=Ge(y,.15):y<0&&(f.peek()?-y>q&&!i()&&(w=-q-Ge(-y-q,.25)):w=Ge(y,.15)),v.style.transform=`translateX(${w*u()}px)`},onEnd({dx:S,vx:y,cancelled:P}){if(P){B(p,!1);return}let q=y*u(),w=m+S*u(),N=r?.offsetWidth||300,_=C()||80,H=h()||80,j=Number(n())||.4;if(i()&&Math.abs(w)>N*.65){let K=w>0?"start":"end",J=w>0?N:-N;D(J,150,"emphasizedAccelerate").then(()=>{a.emit("action",{side:K}),B("")});return}if(w<0&&f.peek()){if(q<-.4||-w>H*j){B("end");return}}else if(w>0&&g.peek()&&(q>.4||w>_*j)){B("start");return}B("")}})}}
             @click=${V}>
          <slot></slot>
        </div>
      </div>`}});import{define as Fd,html as He,css as Dd,vars as Hd,computed as Fe,effect as zt,each as un,signal as Bd}from"../core/alacris.js";import{define as ud,html as Zt,css as fd,vars as md,computed as Zn,signal as gd,effect as Cr,each as bd}from"../core/alacris.js";var eo=md("ui-table-toolbar",{height:"64px",bg:e.color.surface,selectedBg:e.color.secondaryContainer,selectedFg:e.color.onSecondaryContainer,panelBg:e.color.surfaceContainer,radius:e.radius.xs,elevation:e.elevation[2]}),hd=fd`
  :host { display: none; }
  :host(.show) { display: block; }
  .bar {
    display: flex;
    align-items: center;
    gap: ${e.space(3)};
    min-block-size: ${eo.height};
    padding-inline: ${e.space(4)};
    background: ${eo.bg};
  }
  .bar.picking {
    background: ${eo.selectedBg};
    color: ${eo.selectedFg};
  }
  .titles { flex: 1; min-inline-size: 0; }
  .headline {
    margin: 0;
    font: ${e.type.titleLg};
    letter-spacing: ${e.tracking.titleLg};
    color: ${e.color.onSurface};
  }
  .bar.picking .headline { color: inherit; }
  .supporting {
    margin: 0;
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${e.color.onSurfaceVariant};
  }
  .tools {
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    flex: none;
  }
  .quick-filter { inline-size: 220px; }
  .col-wrap { position: relative; }
  .panel {
    position: absolute;
    inset-inline-end: 0;
    inset-block-start: calc(100% + ${e.space(1)});
    z-index: 3;
    min-inline-size: 220px;
    max-block-size: 320px;
    overflow: auto;
    padding: ${e.space(2)};
    background: ${eo.panelBg};
    border-radius: ${eo.radius};
    box-shadow: ${eo.elevation};
    display: flex;
    flex-direction: column;
    gap: ${e.space(1)};
  }
  ${X(".panel")}
`;ud("ui-table-toolbar",{props:{headline:"",supporting:"",selectedCount:0,filter:"",quickFilter:!1,columnMenu:!1,densityMenu:!1,csvExport:!1,columns:[],hiddenColumns:[],density:"standard",disabled:!1},styles:[z,hd],setup(t,o){let{headline:n,supporting:i,selectedCount:a,filter:r,quickFilter:s,columnMenu:l,densityMenu:d,csvExport:c,columns:p,hiddenColumns:m,density:g,disabled:f}=t,u=gd(!1),C=Zn(()=>(a()||0)>0),h=Zn(()=>new Set(m()||[])),D=Zn(()=>!!(n()||i()||C()||s()||l()||d()||c()));Cr(()=>o.classList.toggle("show",D()));let B=L=>{let V=new Set(m()||[]);V.has(L)?V.delete(L):V.add(L),(p()||[]).filter(A=>A&&!V.has(A.key)).length&&o.emit("column-visibility",{hidden:[...V]})};return Cr(()=>{if(!u())return;let L=V=>{o.contains(V.target)||u.set(!1)};return document.addEventListener("pointerdown",L),()=>document.removeEventListener("pointerdown",L)}),Zt`
      <div class=${()=>C()?"bar picking":"bar"} part="bar"
           role="toolbar" aria-label=${()=>n()||"Table toolbar"}>
        <div class="titles" part="titles">
          <div class="headline" id="table-title">
            <slot name="headline">${()=>C()?`${a()} selected`:n()}</slot>
          </div>
          <div class="supporting" ?hidden=${C}>
            <slot name="supporting">${i}</slot>
          </div>
        </div>
        <div class="tools" part="tools">
          ${()=>s()?Zt`
            <div class="quick-filter">
              <ui-search label="Search" value=${r} ?disabled=${f}
                         @input=${L=>o.emit("filter",{value:L.detail.value})}>
              </ui-search>
            </div>`:null}
          ${()=>l()?Zt`
            <div class="col-wrap">
              <ui-icon-button icon="view-column" label="Show columns"
                              disabled=${f}
                              @click=${()=>u.set(!u())}></ui-icon-button>
              ${()=>u()?Zt`
                <div class="panel" role="group" aria-label="Show columns">
                  ${bd(()=>p()||[],L=>Zt`
                      <ui-checkbox label=${()=>L().label}
                                   checked=${()=>!h().has(L().key)}
                                   disabled=${f}
                                   @change=${V=>{V.stopPropagation(),B(L().key)}}>
                      </ui-checkbox>`,L=>L.key)}
                </div>`:null}
            </div>`:null}
          ${()=>d()?Zt`
            <ui-menu @select=${L=>o.emit("density",{density:L.detail.value})}>
              <ui-icon-button slot="anchor" icon="table-rows" label="Density"
                              disabled=${f}></ui-icon-button>
              <ui-menu-item value="compact">Compact</ui-menu-item>
              <ui-menu-item value="standard">Standard</ui-menu-item>
              <ui-menu-item value="comfortable">Comfortable</ui-menu-item>
            </ui-menu>`:null}
          ${()=>c()?Zt`
            <ui-icon-button icon="download" label="Export CSV" disabled=${f}
                            @click=${()=>o.emit("export",{format:"csv"})}>
            </ui-icon-button>`:null}
          <slot name="actions"></slot>
        </div>
      </div>`}});import{define as wd,html as dn,css as zd,vars as Sd,computed as bo}from"../core/alacris.js";import{define as $d,html as cn,css as vd,vars as yd,computed as xd}from"../core/alacris.js";var _t=yd("ui-pagination",{size:"40px",radius:e.radius.full,fg:e.color.onSurfaceVariant,currentBg:e.color.primary,currentFg:e.color.onPrimary,font:e.type.labelLg,tracking:e.tracking.labelLg}),kd=vd`
  :host { display: block; }
  .list {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: ${e.space(1)};
  }
  .item {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-inline-size: calc(${_t.size} + var(--ui-density, 0) * 4px);
    block-size: calc(${_t.size} + var(--ui-density, 0) * 4px);
    border-radius: ${_t.radius};
    font: ${_t.font};
    letter-spacing: ${_t.tracking};
    color: ${_t.fg};
  }
  button.item {
    position: relative;
    isolation: isolate;
    border: none;
    background: transparent;
    padding: 0;
    cursor: pointer;
    user-select: none;
    --ui-icon-size: 1.25rem;
  }
  ${X("button.item")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  button.item:hover .layer { opacity: ${e.state.hover}; }
  button.item:focus-visible .layer { opacity: ${e.state.focus}; }
  button.item:active .layer { opacity: ${e.state.pressed}; }
  button.item.current { background: ${_t.currentBg}; color: ${_t.currentFg}; }
  button.item:disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  button.item.current:disabled {
    background: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContainer} * 100%), transparent);
  }
`,ei=(t,o)=>{let n=[];for(let i=t;i<=o;i++)n.push(i);return n};$d("ui-pagination",{props:{page:1,count:1,siblings:1,boundaries:1,disabled:!1,label:"Pagination"},styles:[z,kd],setup({page:t,count:o,siblings:n,boundaries:i,disabled:a,label:r},s){let l=()=>Math.max(1,Math.floor(o())||1),d=()=>Math.min(Math.max(1,Math.floor(t())||1),l()),c=xd(()=>{let m=l(),g=d(),f=Math.max(0,n()),u=Math.max(0,i()),C=ei(1,Math.min(u,m)),h=ei(Math.max(m-u+1,u+1),m),D=Math.max(Math.min(g-f,m-u-f*2-1),u+2),B=Math.min(Math.max(g+f,u+f*2+2),h.length>0?h[0]-2:m-1);return["prev",...C,...D>u+2?["start-ellipsis"]:u+1<m-u?[u+1]:[],...ei(D,B),...B<m-u-1?["end-ellipsis"]:m-u>u?[m-u]:[],...h,"next"]}),p=m=>{let g=Math.min(Math.max(1,m),l());g!==d()&&(t.set(g),s.emit("change",{page:g}))};return cn`
      <nav part="nav" aria-label=${r}>
        <div class="list" part="list">
          ${()=>{let m=a(),g=d(),f=l();return c().map(u=>{if(u==="prev"||u==="next"){let h=u==="next";return cn`
                  <button type="button" class="item"
                          aria-label=${h?"Next page":"Previous page"}
                          ?disabled=${m||(h?g>=f:g<=1)}
                          @click=${()=>p(h?d()+1:d()-1)}
                          ref=${D=>G(D,{disabled:a,centered:!0})}>
                    <span class="layer" aria-hidden="true"></span>
                    <ui-icon name=${h?"chevron-right":"chevron-left"}></ui-icon>
                  </button>`}if(typeof u=="string")return cn`<span class="item ellipsis" aria-hidden="true">…</span>`;let C=u===g;return cn`
                <button type="button" class=${C?"item current":"item"}
                        aria-label=${`Page ${u}`}
                        aria-current=${C?"page":null}
                        ?disabled=${m}
                        @click=${()=>p(u)}
                        ref=${h=>G(h,{disabled:a,centered:!0})}>
                  <span class="layer" aria-hidden="true"></span>
                  ${u}
                </button>`})}}
        </div>
      </nav>`}});var ti=Sd("ui-table-footer",{height:"52px",fg:e.color.onSurfaceVariant,borderColor:e.color.outlineVariant}),Md=zd`
  :host { display: block; }
  .footer {
    display: flex;
    align-items: center;
    justify-content: flex-end;
    flex-wrap: wrap;
    gap: ${e.space(4)};
    min-block-size: ${ti.height};
    padding-inline: ${e.space(4)};
    border-block-start: 1px solid ${ti.borderColor};
    color: ${ti.fg};
    font: ${e.type.bodySm};
    letter-spacing: ${e.tracking.bodySm};
  }
  .page-size {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(2)};
  }
  .select-wrap {
    position: relative;
    display: inline-flex;
    align-items: center;
    --ui-icon-size: 1.25rem;
  }
  .page-size select {
    appearance: none;
    margin: 0;
    padding: ${e.space(1)} ${e.space(6)} ${e.space(1)} ${e.space(2)};
    border: none;
    border-radius: ${e.radius.xs};
    background: ${e.color.surfaceContainerHighest};
    color: ${e.color.onSurface};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    cursor: pointer;
  }
  .select-wrap ui-icon {
    position: absolute;
    inset-inline-end: ${e.space(1)};
    pointer-events: none;
    color: ${e.color.onSurfaceVariant};
  }
  ${X(".page-size select")}
  .range { font: ${e.type.bodySm}; letter-spacing: ${e.tracking.bodySm}; }
  ui-pagination { flex: none; }
`;wd("ui-table-footer",{props:{page:1,pageSize:0,rowCount:0,pageSizeOptions:[],disabled:!1,label:"Table pagination"},styles:[z,Md],setup({page:t,pageSize:o,rowCount:n,pageSizeOptions:i,disabled:a,label:r},s){let l=bo(()=>Math.max(0,Math.floor(o())||0)),d=bo(()=>Math.max(0,Math.floor(n())||0)),c=bo(()=>{let u=l();return u?Math.max(1,Math.ceil(d()/u)):1}),p=bo(()=>Math.min(Math.max(1,Math.floor(t())||1),c())),m=bo(()=>{let u=i();return u&&u.length?u:[5,10,25]}),g=bo(()=>{let u=d(),C=l();if(!C)return`Total rows: ${u}`;if(!u)return"0 of 0";let h=(p()-1)*C+1,D=Math.min(p()*C,u);return`${h}\u2013${D} of ${u}`}),f=(u,C=l())=>{s.emit("page",{page:u,pageSize:C})};return dn`
      <div class="footer" part="footer">
        ${()=>l()?dn`
          <label class="page-size">
            Rows per page
            <span class="select-wrap">
              <select aria-label="Rows per page" ?disabled=${a}
                      .value=${()=>String(l())}
                      @change=${u=>f(1,+u.target.value)}>
                ${()=>m().map(u=>dn`<option value=${u}>${u}</option>`)}
              </select>
              <ui-icon name="arrow-drop-down"></ui-icon>
            </span>
          </label>`:null}
        <span class="range" part="range">${g}</span>
        ${()=>l()?dn`
          <ui-pagination page=${p} count=${c} disabled=${a}
                         label=${r}
                         @change=${u=>{u.stopPropagation(),f(u.detail.page)}}>
          </ui-pagination>`:null}
      </div>`}});import{define as Cd,html as Ld,css as Vd,vars as Ed,computed as oi}from"../core/alacris.js";var pn=Ed("ui-progress",{height:"4px",radius:e.radius.full,trackBg:e.color.surfaceContainerHighest,barBg:e.color.primary}),Ad=Vd`
  :host { display: block; inline-size: 100%; }
  .track {
    position: relative;
    block-size: ${pn.height};
    background: ${pn.trackBg};
    border-radius: ${pn.radius};
    overflow: hidden;
  }
  .bar {
    position: absolute;
    inset-block: 0;
    inset-inline-start: 0;
    inline-size: 100%;
    background: ${pn.barBg};
    border-radius: inherit;
  }
  .track:not(.indeterminate) .bar1 {
    inline-size: var(--ui-progress-pct, 0%);
    transition: inline-size ${e.duration.short4} ${e.easing.standard};
  }
  .bar2 { display: none; }

  @keyframes ui-progress-i1 {
    0%   { transform: translateX(-100%) scaleX(0.5); }
    30%  { transform: translateX(-10%) scaleX(0.7); }
    60%  { transform: translateX(100%) scaleX(0.35); }
    100% { transform: translateX(100%) scaleX(0.35); }
  }
  @keyframes ui-progress-i2 {
    0%   { transform: translateX(-100%) scaleX(0.6); }
    40%  { transform: translateX(-100%) scaleX(0.6); }
    70%  { transform: translateX(15%) scaleX(0.5); }
    100% { transform: translateX(101%) scaleX(0.2); }
  }
  .indeterminate .bar { transform: translateX(-100%); transform-origin: left center; }
  .indeterminate .bar1 {
    animation: ui-progress-i1 calc(${e.duration.extraLong4} * 2) ${e.easing.linear} infinite;
  }
  .indeterminate .bar2 {
    display: block;
    animation: ui-progress-i2 calc(${e.duration.extraLong4} * 2) ${e.easing.linear} infinite;
  }
  /* The keyframes translate along physical x; mirror the rail so the bars
     sweep right to left. The determinate bar is already logical. */
  :host(:dir(rtl)) .indeterminate { scale: -1 1; }
`;Cd("ui-progress",{props:{value:-1,max:100,label:""},styles:[z,Ad],setup({value:t,max:o,label:n}){let i=oi(()=>t()<0),a=oi(()=>Math.min(Math.max(t(),0),o()||100)),r=oi(()=>Math.round(a()/(o()||100)*1e4)/100);return Ld`
      <div part="track"
           class=${()=>`track${i()?" indeterminate":""}`}
           role="progressbar"
           aria-label=${()=>n()||null}
           aria-valuemin="0"
           aria-valuemax=${o}
           aria-valuenow=${()=>i()?null:String(a())}
           style=${()=>i()?null:{"--ui-progress-pct":r()+"%"}}>
        <div class="bar bar1" part="bar"></div>
        <div class="bar bar2" aria-hidden="true"></div>
      </div>`}});var ge=Hd("ui-table",{rowHeight:"52px",denseRowHeight:"40px",comfortableRowHeight:"56px",checkCol:"52px",borderColor:e.color.outlineVariant,headerFg:e.color.onSurfaceVariant,headerBg:e.color.surface,fg:e.color.onSurface,bg:e.color.surface,hoverBg:e.color.surfaceContainerLow,selectedBg:`color-mix(in srgb, ${e.color.primary} 8%, ${e.color.surface})`,stripeBg:e.color.surfaceContainerLow,groupBg:e.color.surfaceContainerLow,aggFg:e.color.primary,radius:e.radius.md}),Pd=Dd`
  :host { display: block; }
  .root {
    display: flex;
    flex-direction: column;
    position: relative;
    background: ${ge.bg};
    color: ${ge.fg};
  }
  .root.outlined {
    border: 1px solid ${ge.borderColor};
    border-radius: ${ge.radius};
    overflow: hidden;
  }
  .loading {
    position: absolute;
    inset-inline: 0;
    inset-block-start: 0;
    z-index: 2;
  }
  .scroller { overflow: auto; max-block-size: var(--ui-table-max-height, none); }

  /* Markup mode is a real <table>. Data mode is display:table — Alacris
     cannot put bindings as children of <tr>/<tbody> (the parser drops them). */
  table, .grid {
    inline-size: 100%;
    border-collapse: collapse;
    color: ${ge.fg};
  }
  .grid { display: table; }
  .thead, .tbody, .tfoot { display: table-row-group; }
  .tr { display: table-row; }
  caption {
    position: absolute;
    inline-size: 1px; block-size: 1px; overflow: hidden;
    clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap;
  }
  tr, .tr { block-size: calc(${ge.rowHeight} + var(--ui-density, 0) * 4px); }
  :host(.compact) tr, :host(.compact) .tr,
  :host([dense]) tr, :host([dense]) .tr {
    block-size: calc(${ge.denseRowHeight} + var(--ui-density, 0) * 4px);
  }
  :host(.comfortable) tr, :host(.comfortable) .tr {
    block-size: calc(${ge.comfortableRowHeight} + var(--ui-density, 0) * 4px);
  }
  th, td, .th, .td {
    display: table-cell;
    padding-inline: ${e.space(4)};
    border-block-end: 1px solid ${ge.borderColor};
    white-space: nowrap;
    vertical-align: middle;
  }
  tbody tr:last-child td, .tbody .tr:last-child .td { border-block-end: none; }
  th, .th {
    font: ${e.type.labelLg};
    letter-spacing: ${e.tracking.labelLg};
    color: ${ge.headerFg};
    text-align: start;
    background: ${ge.headerBg};
  }
  td, .td {
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
  }
  .numeric, [data-numeric] { text-align: end; font-variant-numeric: tabular-nums; }
  .center { text-align: center; }
  .end { text-align: end; }
  .agg-label {
    display: block;
    font: ${e.type.labelSm};
    letter-spacing: ${e.tracking.labelSm};
    color: ${e.color.onSurfaceVariant};
    text-transform: lowercase;
  }

  tbody tr, .tbody .tr {
    transition: background-color ${e.duration.short2} ${e.easing.standard};
  }
  tbody tr:hover, .tbody .tr:hover { background: ${ge.hoverBg}; }
  tbody tr[aria-selected="true"], .tbody .tr[aria-selected="true"] { background: ${ge.selectedBg}; }
  tbody tr[aria-selected="true"]:hover, .tbody .tr[aria-selected="true"]:hover {
    background: color-mix(in srgb, ${e.color.primary} 12%, ${e.color.surface});
  }
  :host([striped]) tbody tr:nth-child(even):not([aria-selected="true"]):not(:hover),
  :host([striped]) .tbody .tr:nth-child(even):not(.group):not(.total):not([aria-selected="true"]):not(:hover) {
    background: ${ge.stripeBg};
  }
  .tr.group { background: ${ge.groupBg}; font: ${e.type.labelLg}; }
  .tr.group:hover { background: ${ge.hoverBg}; }
  .tr.total { font: ${e.type.labelLg}; color: ${ge.aggFg}; }
  .agg { color: ${ge.aggFg}; font-variant-numeric: tabular-nums; }

  :host([sticky-header]) thead th, :host([sticky-header]) .thead .th {
    position: sticky; inset-block-start: 0; z-index: 1; background: ${ge.headerBg};
  }
  :host([sticky-first]) .pin {
    position: sticky; inset-inline-start: 0; z-index: 1; background: ${ge.headerBg};
  }
  :host([sticky-first]) .td.pin { background: ${ge.bg}; }
  :host([sticky-first]) .tbody .tr:hover .td.pin { background: ${ge.hoverBg}; }
  :host([sticky-first]) .tbody .tr[aria-selected="true"] .td.pin { background: ${ge.selectedBg}; }
  :host([sticky-first]) .pin-data { inset-inline-start: ${ge.checkCol}; }
  :host([sticky-first]) .pin { box-shadow: 4px 0 8px rgb(var(--ui-shadow-rgb) / 0.08); }

  .check {
    inline-size: ${ge.checkCol};
    min-inline-size: ${ge.checkCol};
    padding-inline: ${e.space(1)};
    text-align: center;
  }
  .check ui-checkbox::part(label) {
    position: absolute; inline-size: 1px; block-size: 1px; overflow: hidden;
    clip: rect(0 0 0 0); clip-path: inset(50%); white-space: nowrap;
  }

  button.sort, button.group-toggle {
    position: relative; isolation: isolate;
    display: inline-flex; align-items: center; gap: ${e.space(1)};
    margin: 0; padding: ${e.space(1)} ${e.space(2)};
    border: none; border-radius: ${e.radius.xs};
    background: transparent; color: inherit; font: inherit;
    letter-spacing: inherit; cursor: pointer;
    --ui-icon-size: 1.125rem;
  }
  button.sort { margin-inline: calc(${e.space(2)} * -1); }
  ${X("button.sort")}
  ${X("button.group-toggle")}
  button.sort .layer, button.group-toggle .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit; background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  button.sort:hover .layer, button.group-toggle:hover .layer { opacity: ${e.state.hover}; }
  button.sort:focus-visible .layer, button.group-toggle:focus-visible .layer { opacity: ${e.state.focus}; }
  button.sort:active .layer, button.group-toggle:active .layer { opacity: ${e.state.pressed}; }
  button.sort ui-icon {
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard},
                transform ${e.duration.short4} ${e.easing.standard};
  }
  .th:hover button.sort ui-icon,
  th:hover button.sort ui-icon,
  button.sort:focus-visible ui-icon,
  [aria-sort="ascending"] button.sort ui-icon,
  [aria-sort="descending"] button.sort ui-icon { opacity: 1; }
  [aria-sort="descending"] button.sort ui-icon { transform: rotate(180deg); }

  .empty {
    text-align: center; white-space: normal;
    color: ${e.color.onSurfaceVariant};
    font: ${e.type.bodyMd}; letter-spacing: ${e.tracking.bodyMd};
    padding-block: ${e.space(6)};
  }
  .tr.empty-row, .tr.empty-row .empty { display: block; }
  .tr.empty-row .empty { inline-size: 100%; }

  :host([loading]) .scroller { pointer-events: none; opacity: 0.72; }
`,Lr=(t,o)=>{let n=t.cells&&t.cells[o]||t.children[o];if(!n)return"";if(n.dataset.sort!=null)return n.dataset.sort;let i=n.textContent.trim(),a=+i.replace(/,/g,"");return i!==""&&!Number.isNaN(a)?a:i},ni=t=>t.numeric?"numeric":t.align==="center"?"center":t.align==="end"?"end":"";Fd("ui-table",{props:{label:"",headline:"",supporting:"",variant:"outlined",density:"standard",dense:!1,stickyHeader:!1,stickyFirst:!1,striped:!1,loading:!1,maxHeight:"",selectable:"none",selected:[],columns:[],rows:[],getRowId:null,sortBy:"",sortDir:"asc",sortMode:"client",filter:"",groupBy:"",expandedGroups:[],hiddenColumns:[],page:1,pageSize:0,rowCount:0,paginationMode:"client",pageSizeOptions:[],quickFilter:!1,columnMenu:!1,densityMenu:!1,csvExport:!1,csvFileName:"table.csv",emptyText:"No results"},styles:[z,Pd],setup(t,o){let{label:n,headline:i,supporting:a,variant:r,density:s,dense:l,stickyHeader:d,stickyFirst:c,striped:p,loading:m,maxHeight:g,selectable:f,selected:u,columns:C,rows:h,getRowId:D,sortBy:B,sortDir:L,sortMode:V,filter:$,groupBy:A,expandedGroups:v,hiddenColumns:S,page:y,pageSize:P,rowCount:q,paginationMode:w,pageSizeOptions:N,quickFilter:_,columnMenu:H,densityMenu:j,csvExport:K,csvFileName:J,emptyText:Y}=t,F=Fe(()=>l()&&s()==="standard"?"compact":s()||"standard");zt(()=>o.toggleAttribute("dense",l())),zt(()=>{o.classList.toggle("compact",F()==="compact"),o.classList.toggle("comfortable",F()==="comfortable")}),zt(()=>o.toggleAttribute("sticky-header",d())),zt(()=>o.toggleAttribute("sticky-first",c())),zt(()=>o.toggleAttribute("striped",p())),zt(()=>o.toggleAttribute("loading",m())),zt(()=>o.setAttribute("variant",r()||"outlined")),zt(()=>{let x=f()||"none";x==="none"?o.removeAttribute("selectable"):o.setAttribute("selectable",x)}),zt(()=>{g()?o.style.setProperty("--ui-table-max-height",g()):o.style.removeProperty("--ui-table-max-height")});let se=Ri(null),be=(x,T)=>{let te=D();return typeof te=="function"?te(x,T):se(x,T)},Me=Fe(()=>C()&&C().length>0||h()&&h().length>0),Ae=Fe(()=>{let x=v();return x&&x.length?new Set(x):null}),Ve=Fe(()=>Dn({rows:h()||[],columns:C()||[],hiddenColumns:S()||[],filter:$(),sortBy:B(),sortDir:L(),sortMode:V(),groupBy:A(),expanded:Ae(),page:y(),pageSize:P(),paginationMode:w(),rowCount:q(),idOf:be})),Ce=Fe(()=>Ve().cols),he=Fe(()=>Ve().visible),Ke=Fe(()=>Ve().list),E=Fe(()=>Ve().totals),W=Fe(()=>Ve().filteredCount),Q=Fe(()=>Object.keys(E()).length>0&&Ke().length>0),de=Fe(()=>f()==="multiple"),pe=Fe(()=>f()==="multiple"||f()==="single"),Ee=Fe(()=>new Set(u()||[])),I=Fe(()=>he().filter(x=>x.type==="row").map(x=>x.id)),ce=Fe(()=>{let x=I();return x.length>0&&x.every(T=>Ee().has(T))}),Pe=Fe(()=>{let x=I(),T=x.filter(te=>Ee().has(te)).length;return T>0&&T<x.length}),Ne=x=>{u.set(x),o.emit("change",{selected:x})},Bt=x=>{if(f()==="single"){Ne(Ee().has(x)?[]:[x]);return}let T=new Set(u()||[]);T.has(x)?T.delete(x):T.add(x),Ne([...T])},Ct=()=>{if(ce()){let x=new Set(I());Ne((u()||[]).filter(T=>!x.has(T)))}else{let x=new Set(u()||[]);for(let T of I())x.add(T);Ne([...x])}},M=x=>{let T;B()!==x?T="asc":L()==="asc"?T="desc":T="none",B.set(T==="none"?"":x),T!=="none"&&L.set(T),o.emit("sort",{key:T==="none"?"":x,dir:T})},re=x=>{let T=Ve().items.filter(dt=>dt.type==="group").map(dt=>dt.key),te=Ae(),ue=new Set(te||T),fe=!ue.has(x);fe?ue.add(x):ue.delete(x),v.set([...ue]),o.emit("group",{key:x,expanded:fe,expandedGroups:[...ue]})},ve=Fe(()=>Ce()[0]?.key),me=(x,T)=>{if(typeof T.render=="function")return T.render(x,T);let te=x==null?"":x[T.key];return te??""},Xe=x=>{let T=Ce()[0];if(!T)return String(be(x,0));let te=x==null?"":x[T.key];return te==null||te===""?String(be(x,0)):String(te)},Lt=(x,T)=>c()&&x.key===ve()?T?"pin pin-data":"pin":"",Kt=Bd(null),Pt=x=>{if(Me.peek())return;let T=x.parentNode;for(let te of x.assignedElements())te.localName==="table"&&(T.append(te),yo(te),Kt.set(te))},yo=x=>{x.querySelectorAll("th[data-numeric], td[data-numeric]").forEach(T=>T.classList.add("numeric")),x.querySelectorAll("thead th[data-numeric], thead th.numeric").forEach(T=>{let te=[...T.parentElement.children].indexOf(T);for(let ue of x.querySelectorAll("tbody > tr"))ue.children[te]?.classList.add("numeric")}),x.querySelectorAll("thead th[data-sortable]").forEach(T=>{if(T.dataset.uiEnhanced)return;T.dataset.uiEnhanced="1";let te=T.dataset.key||String([...T.parentElement.children].indexOf(T)),ue=T.textContent.trim(),fe=document.createElement("button");for(fe.type="button",fe.className="sort",fe.setAttribute("aria-label",`Sort by ${ue}`);T.firstChild;)fe.append(T.firstChild);let dt=document.createElement("ui-icon");dt.setAttribute("name","arrow-upward"),fe.append(dt);let Et=document.createElement("span");Et.className="layer",Et.setAttribute("aria-hidden","true"),fe.prepend(Et),T.append(fe),G(fe),fe.addEventListener("click",()=>{if(M(te),x.querySelectorAll("thead th[data-sortable]").forEach(Ye=>{(Ye.dataset.key||String([...Ye.parentElement.children].indexOf(Ye)))===B()?Ye.setAttribute("aria-sort",L()==="desc"?"descending":"ascending"):Ye.removeAttribute("aria-sort")}),!B()||V()==="server")return;let k=x.querySelector("tbody");if(!k)return;let U=[...T.parentElement.children].indexOf(T),Z=L()==="desc"?-1:1,ye=[...k.querySelectorAll("tr")];ye.sort((Ye,We)=>Z*Ln(Lr(Ye,U),Lr(We,U)));for(let Ye of ye)k.appendChild(Ye)})})};zt(()=>{let x=Kt();if(!x)return;let T=n();T&&!x.caption?x.setAttribute("aria-label",T):T||x.removeAttribute("aria-label")});let b=Fe(()=>{let x=(u()||[]).length;return pe()&&x?`${x} selected`:i()||n()||null}),R=(x,T,te)=>{x.composedPath().some(fe=>fe.localName==="button"||fe.localName==="a"||fe.localName==="input"||fe.localName==="ui-checkbox"||fe.localName==="ui-icon-button"||fe.localName==="select")||(o.emit("row-click",{id:te,row:T}),pe()&&Bt(te))},le=Fe(()=>Me()&&he().length===0&&!m()),we=Fe(()=>Me()&&(P()>0||W()>=0)),Ie=x=>He`
      <div role="columnheader"
           class=${()=>["th",ni(x()),Lt(x(),pe())].filter(Boolean).join(" ")}
           style=${()=>x().width?{width:x().width}:null}
           aria-sort=${()=>{let T=x();return T.sortable?B()!==T.key?"none":L()==="desc"?"descending":"ascending":null}}>
        ${()=>{let T=x(),te=T.sortable?He`<button type="button" class="sort"
                      aria-label=${()=>B()!==T.key?`Sort by ${T.label}`:`${T.label}, sorted ${L()==="desc"?"descending":"ascending"}`}
                      @click=${()=>M(T.key)}
                      ref=${ue=>G(ue)}>
                    <span class="layer" aria-hidden="true"></span>
                    ${T.label}
                    <ui-icon name="arrow-upward"></ui-icon>
                  </button>`:T.label;return T.aggregate?He`<div>${te}<span class="agg-label">${T.aggregate}</span></div>`:te}}
      </div>`,Vt=(x,T)=>{let te=T(),ue=x(),fe,dt=!1;return ue.type==="group"?te.key===A()?fe=He`
            <button type="button" class="group-toggle"
                    aria-expanded=${String(ue.expanded)}
                    aria-label=${`${ue.expanded?"Collapse":"Expand"} ${ue.label}`}
                    @click=${Et=>{Et.stopPropagation(),re(ue.key)}}
                    ref=${Et=>G(Et)}>
              <span class="layer" aria-hidden="true"></span>
              <ui-icon name=${ue.expanded?"expand-more":"chevron-right"}></ui-icon>
              ${ue.label} (${ue.count})
            </button>`:te.aggregate?(fe=En(ue.aggregates[te.key]),dt=!0):fe="":fe=me(ue.row,te),He`
        <div role=${ue.type==="group"?"rowheader":"cell"}
             class=${()=>["td",ni(te),Lt(te,pe()),dt?"agg":"",ue.depth?"nested":""].filter(Boolean).join(" ")}>
          ${fe}
        </div>`},xo=()=>He`
      <div class="grid" part="table" role="table"
           aria-label=${b}
           aria-busy=${()=>m()?"true":null}
           aria-rowcount=${()=>P()?1+W()+(Q()?1:0):null}
           aria-colcount=${()=>Ce().length+(pe()?1:0)}>
        <div class="thead" role="rowgroup">
          <div class="tr" role="row" aria-rowindex="1">
            ${()=>pe()?He`
              <div class=${()=>c()?"th check pin":"th check"} role="columnheader">
                ${()=>de()?He`
                  <ui-checkbox label="Select all rows on this page"
                               checked=${ce} indeterminate=${Pe}
                               disabled=${m}
                               @change=${x=>{x.stopPropagation(),Ct()}}>
                  </ui-checkbox>`:null}
              </div>`:null}
            ${un(()=>Ce(),Ie,x=>x.key)}
          </div>
        </div>
        <div class="tbody" role="rowgroup">
          ${()=>le()?He`
            <div class="tr empty-row" role="row">
              <div class="td empty" role="cell"><slot name="empty">${Y}</slot></div>
            </div>`:null}
          ${un(()=>he(),x=>He`
              <div class=${()=>`tr${x().type==="group"?" group":""}`}
                   role="row"
                   aria-selected=${()=>x().type==="row"&&pe()?String(Ee().has(x().id)):null}
                   aria-expanded=${()=>x().type==="group"?String(x().expanded):null}
                   @click=${T=>x().type==="row"&&R(T,x().row,x().id)}>
                ${()=>pe()?He`
                  <div class=${()=>c()?"td check pin":"td check"} role="cell"
                       @click=${T=>T.stopPropagation()}>
                    ${()=>x().type==="row"?He`
                      <ui-checkbox label=${()=>`Select ${Xe(x().row)}`}
                                   checked=${()=>Ee().has(x().id)}
                                   disabled=${m}
                                   @change=${T=>{T.stopPropagation(),Bt(x().id)}}>
                      </ui-checkbox>`:null}
                  </div>`:null}
                ${un(()=>Ce(),T=>Vt(x,T),T=>T.key)}
              </div>`,x=>String(x.id))}
        </div>
        ${()=>Q()?He`
          <div class="tfoot" role="rowgroup">
            <div class="tr total" role="row">
              ${()=>pe()?He`<div class="td check" role="cell"></div>`:null}
              ${un(()=>Ce(),x=>He`
                <div role="cell"
                     class=${()=>["td",ni(x()),x().aggregate?"agg":""].filter(Boolean).join(" ")}>
                  ${()=>x().key===ve()?"Total":x().aggregate?En(E()[x().key]):""}
                </div>`,x=>x.key)}
            </div>
          </div>`:null}
      </div>`;return He`
      <div class=${()=>`root ${r()||"outlined"}`} part="container">
        <slot name="toolbar">
          <ui-table-toolbar headline=${i} supporting=${a}
                            selected-count=${()=>(u()||[]).length}
                            filter=${$}
                            quick-filter=${_}
                            column-menu=${H}
                            density-menu=${j}
                            csv-export=${K}
                            columns=${()=>(C()||[]).map(x=>typeof x=="string"?{key:x,label:x}:{key:x.key,label:x.label||x.key})}
                            hidden-columns=${S}
                            density=${F}
                            disabled=${m}
                            @filter=${x=>{x.stopPropagation(),$.set(x.detail.value),o.emit("filter",x.detail)}}
                            @density=${x=>{x.stopPropagation(),s.set(x.detail.density),l.set(x.detail.density==="compact"),o.emit("density",x.detail)}}
                            @column-visibility=${x=>{x.stopPropagation(),S.set(x.detail.hidden),o.emit("column-visibility",x.detail)}}
                            @export=${x=>{x.stopPropagation();let T=J()||"table.csv";Fn(T,An(Ke(),Ce())),o.emit("export",{format:"csv",filename:T})}}>
            <slot name="headline" slot="headline"></slot>
            <slot name="supporting" slot="supporting"></slot>
            <slot name="actions" slot="actions"></slot>
          </ui-table-toolbar>
        </slot>
        ${()=>m()?He`<ui-progress class="loading" label="Loading"></ui-progress>`:null}
        <div class="scroller">
          ${()=>Me()?xo():He`
            <slot ref=${x=>{x.addEventListener("slotchange",()=>Pt(x)),Pt(x)}}></slot>`}
        </div>
        <slot name="footer">
          ${()=>we()?He`
            <ui-table-footer page=${y} page-size=${P}
                             row-count=${W}
                             page-size-options=${N}
                             disabled=${m}
                             @page=${x=>{x.stopPropagation(),y.set(x.detail.page),x.detail.pageSize&&P.set(x.detail.pageSize),o.emit("page",x.detail)}}>
            </ui-table-footer>`:null}
        </slot>
      </div>`}});import{define as Wd,html as jd,css as _d,vars as Ud,effect as Kd,computed as ri,signal as ai,onCleanup as Xd}from"../core/alacris.js";import{define as Rd,html as Td,css as Id,vars as Od,effect as qd}from"../core/alacris.js";var ii=Od("ui-carousel-item",{bg:e.color.surfaceContainerHighest,fg:e.color.onSurface,radius:e.radius.xl}),Nd=Id`
  :host {
    display: block;
    flex: 0 0 var(--ui-carousel-item-basis, 40%);
    scroll-snap-align: start;
    min-inline-size: 0;
    transition: flex-basis ${e.duration.medium2} ${e.easing.standard};
  }
  :host(:last-child) { scroll-snap-align: end; }
  .surface {
    block-size: 100%;
    overflow: hidden;
    background: ${ii.bg};
    color: ${ii.fg};
    border-radius: ${ii.radius};
  }
`;Rd("ui-carousel-item",{props:{selected:!1},styles:[z,Nd],setup({selected:t},o){return qd(()=>o.toggleAttribute("selected",t())),Td`<div class="surface" part="surface" role="group"
                     aria-roledescription="slide"><slot></slot></div>`}});var Ro=Ud("ui-carousel",{gap:e.space(2),height:"200px",heroSize:"80%",controlFg:e.color.onSurface,itemBasis:"40%"}),Yd=_d`
  :host { display: block; position: relative; }
  .root { position: relative; }
  .viewport {
    overflow-x: auto;
    overflow-y: hidden;
    scroll-snap-type: x mandatory;
    scrollbar-width: none;
    block-size: ${Ro.height};
    --ui-carousel-item-basis: ${Ro.itemBasis};
  }
  .viewport::-webkit-scrollbar { display: none; }
  .track {
    display: flex;
    align-items: stretch;
    gap: ${Ro.gap};
    block-size: 100%;
    padding-inline: ${e.space(2)};
  }
  .track > slot { display: contents; }
  .uncontained { --ui-carousel-item-basis: 56%; }
  .hero { --ui-carousel-item-basis: ${Ro.heroSize}; }
  .hero ::slotted(ui-carousel-item) {
    transition: opacity ${e.duration.medium2} ${e.easing.standard};
    opacity: 0.75;
  }
  .hero ::slotted(ui-carousel-item[selected]) {
    opacity: 1;
  }
  .prev, .next {
    position: absolute;
    inset-block-start: 50%;
    translate: 0 -50%;
    z-index: 1;
    color: ${Ro.controlFg};
  }
  .prev { inset-inline-start: ${e.space(1)}; }
  .next { inset-inline-end: ${e.space(1)}; }
  ${X(".prev")}
  ${X(".next")}
`;Wd("ui-carousel",{props:{index:0,variant:"multi-browse",label:""},styles:[z,Yd],setup({index:t,variant:o,label:n},i){let a=ai(0),r=ai(0),s=ai(0),l=()=>a.update(w=>w+1),d=()=>[...i.querySelectorAll("ui-carousel-item")],c=null,p=!1,m=0,g=0,f=w=>{let N=Math.max(0,d().length-1);return Math.max(0,Math.min(N,w))},u=()=>{c&&(r.set(c.scrollLeft),s.set(Math.max(0,c.scrollWidth-c.clientWidth)))},C=!0,h=()=>{let w=++g;p=!0,m&&clearTimeout(m);let N=()=>{w===g&&(p=!1,m=0,u())};c.addEventListener("scrollend",N,{once:!0}),m=setTimeout(N,500)},D=w=>{let N=d();if(!N.length||!c)return 0;let _=f(w),H=Math.max(0,c.scrollWidth-c.clientWidth);if(_===0)return 0;if(_===N.length-1&&N.length>1)return H;let j=c.querySelector(".track"),K=j&&parseFloat(getComputedStyle(j).paddingInlineStart)||8,J=N[_];if(!J)return 0;let Y=J.offsetLeft-K;return Math.max(0,Math.min(H,Y))},B=w=>{let N=d();if(!N.length)return;let _=t.peek(),H=c?Math.max(0,c.scrollWidth-c.clientWidth):0,j=c&&c.clientWidth>0&&H>0,K=f(w);if(j){let J=c.scrollLeft;if(w<_){for(let Y=_-1;Y>=0;Y--)if(D(Y)<J-5||Y===0){K=Y;break}}else if(w>_){for(let Y=_+1;Y<N.length;Y++)if(D(Y)>J+5||Y===N.length-1&&J<H-5){K=Y;break}}if(K===_&&Math.abs(D(K)-J)<2)return}C=!0,t.set(K),i.emit("change",{index:K})},L=()=>{let w=d(),N=f(t.peek());if(!w[N]||!c||typeof c.scrollTo!="function")return;let H=D(N);if(Math.abs(H-c.scrollLeft)<1){u();return}h(),c.scrollTo({left:H,behavior:xn()?"auto":"smooth"})};Kd(()=>{a();let w=f(t());d().forEach((N,_)=>{N.selected=_===w}),(C||!c)&&(C=!1,requestAnimationFrame(L))});let $=()=>{u()},A=()=>{if(u(),p)return;let w=d();if(!w.length||!c)return;let N=c.scrollLeft,_=c.scrollWidth-c.clientWidth,H=0;if(_>1&&N>=_-2)H=w.length-1;else if(N<=2)H=0;else{let j=c.getBoundingClientRect().left,K=1/0;w.forEach((J,Y)=>{let F=Math.abs(J.getBoundingClientRect().left-j);F<K&&(K=F,H=Y)})}H!==t.peek()&&(t.set(H),i.emit("change",{index:H}))},v=w=>{w.key==="ArrowRight"||w.key==="ArrowDown"?(w.preventDefault(),B(t()+1)):w.key==="ArrowLeft"||w.key==="ArrowUp"?(w.preventDefault(),B(t()-1)):w.key==="Home"?(w.preventDefault(),B(0)):w.key==="End"&&(w.preventDefault(),B(d().length-1))},S=w=>{c?.removeEventListener("scrollend",A),c?.removeEventListener("scroll",$),c=w,w.addEventListener("scrollend",A),w.addEventListener("scroll",$,{passive:!0}),requestAnimationFrame(()=>{u(),L()})};Xd(()=>{m&&clearTimeout(m),c?.removeEventListener("scrollend",A),c?.removeEventListener("scroll",$)});let y=ri(()=>`viewport ${o()}`),P=ri(()=>{a();let w=t();return w<=0?!0:o()!=="hero"&&c&&c.clientWidth>0?r()<=1&&w<=0:w<=0}),q=ri(()=>{a();let w=d().length;if(w===0||t()>=w-1)return!0;if(o()!=="hero"&&c&&c.clientWidth>0){let _=s();if(_>1&&r()>=_-2)return!0}return!1});return jd`
      <div class="root" role="region" aria-roledescription="carousel"
           aria-label=${()=>n()||null} @keydown=${v}>
        <ui-icon-button class="prev" part="prev" variant="tonal"
                        icon="chevron-left" label="Previous"
                        ?disabled=${P} @click=${()=>B(t()-1)}></ui-icon-button>
        <div class=${y} part="viewport" tabindex="0" ref=${S}>
          <div class="track" part="track">
            <slot @slotchange=${l}></slot>
          </div>
        </div>
        <ui-icon-button class="next" part="next" variant="tonal"
                        icon="chevron-right" label="Next"
                        ?disabled=${q} @click=${()=>B(t()+1)}></ui-icon-button>
      </div>`}});import{define as Gd,html as si,css as Jd,vars as Qd,computed as Vr}from"../core/alacris.js";var Er={info:"info",success:"check-circle",warning:"warning",error:"error"},To=Qd("ui-alert",{radius:e.radius.sm,padding:e.space(4),gap:e.space(3),font:e.type.bodyMd,titleFont:e.type.titleSm}),Zd=Jd`
  :host { display: block; }
  .container {
    display: flex;
    align-items: flex-start;
    gap: ${To.gap};
    padding: ${To.padding};
    border: 1px solid transparent; /* structural: keeps outlined the same size */
    border-radius: ${To.radius};
    font: ${To.font};
    letter-spacing: ${e.tracking.bodyMd};
  }
  .icon { flex: none; --ui-icon-size: 1.375rem; }
  .content { flex: 1; min-inline-size: 0; }
  .title {
    font: ${To.titleFont};
    letter-spacing: ${e.tracking.titleSm};
    margin-block-end: ${e.space(1)};
  }
  .action { flex: none; align-self: center; display: flex; align-items: center; }

  /* tonal — severity container bg, on-container fg */
  .tonal.info    { background: ${e.color.infoContainer};    color: ${e.color.onInfoContainer}; }
  .tonal.success { background: ${e.color.successContainer}; color: ${e.color.onSuccessContainer}; }
  .tonal.warning { background: ${e.color.warningContainer}; color: ${e.color.onWarningContainer}; }
  .tonal.error   { background: ${e.color.errorContainer};   color: ${e.color.onErrorContainer}; }

  /* filled — severity bg, on-severity fg */
  .filled.info    { background: ${e.color.info};    color: ${e.color.onInfo}; }
  .filled.success { background: ${e.color.success}; color: ${e.color.onSuccess}; }
  .filled.warning { background: ${e.color.warning}; color: ${e.color.onWarning}; }
  .filled.error   { background: ${e.color.error};   color: ${e.color.onError}; }

  /* outlined — transparent bg, severity fg + border */
  .outlined { background: transparent; border-color: currentColor; }
  .outlined.info    { color: ${e.color.info}; }
  .outlined.success { color: ${e.color.success}; }
  .outlined.warning { color: ${e.color.warning}; }
  .outlined.error   { color: ${e.color.error}; }

  .close {
    position: relative;
    isolation: isolate;
    flex: none;
    align-self: center;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    inline-size: 28px;
    block-size: 28px;
    padding: 0;
    border: none;
    border-radius: ${e.radius.full};
    background: transparent;
    color: inherit;
    cursor: pointer;
    --ui-icon-size: 18px;
  }
  ${X(".close")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit; background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .close:hover .layer { opacity: ${e.state.hover}; }
  .close:focus-visible .layer { opacity: ${e.state.focus}; }
  .close:active .layer { opacity: ${e.state.pressed}; }
`;Gd("ui-alert",{props:{severity:"info",variant:"tonal",dismissible:!1,icon:"",title:""},styles:[z,Zd],setup({severity:t,variant:o,dismissible:n,icon:i,title:a},r){r.hasAttribute("role")||r.setAttribute("role","status");let s=Vr(()=>`container ${o()} ${t()}`),l=Vr(()=>i()||Er[t()]||Er.info),d=!1,c=()=>{if(d)return;d=!0,r.inert=!0;let p=r.scrollHeight||0;if(!p){r.emit("dismiss");return}r.style.overflow="hidden";let m=ie(r,[{blockSize:`${p}px`,opacity:1},{blockSize:"0px",opacity:0}],{duration:"medium1",easing:"emphasizedAccelerate"});ko(m).then(()=>r.emit("dismiss"))};return si`
      <div class=${s} part="container">
        <ui-icon class="icon" part="icon" name=${l}></ui-icon>
        <div class="content">
          ${()=>a()?si`<div class="title" part="title">${a}</div>`:null}
          <div class="message" part="message"><slot></slot></div>
        </div>
        <div class="action" part="action"><slot name="action"></slot></div>
        ${()=>n()?si`<button class="close" part="close" type="button" aria-label="Dismiss"
                      @click=${c} ref=${p=>G(p,{centered:!0})}>
                  <span class="layer" aria-hidden="true"></span>
                  <ui-icon name="close"></ui-icon>
                </button>`:null}
      </div>`}});import{define as ep,html as tp,svg as op,css as np,vars as ip,computed as li,effect as rp}from"../core/alacris.js";var fn=ip("ui-spinner",{size:"48px",color:e.color.primary,trackColor:"transparent"}),ap=20,Ar=2*Math.PI*ap,sp=np`
  :host {
    display: inline-flex;
    inline-size: ${fn.size};
    block-size: ${fn.size};
    flex: none;
    color: ${fn.color};
  }
  .progress, svg { inline-size: 100%; block-size: 100%; }
  svg { transform: rotate(-90deg); } /* start determinate sweep at 12 o'clock */
  circle { fill: none; stroke-width: 4; }
  .track { stroke: ${fn.trackColor}; }
  .arc {
    stroke: currentColor;
    stroke-linecap: round;
    transition: stroke-dashoffset ${e.duration.short4} ${e.easing.standard};
  }

  @keyframes ui-spinner-rotate {
    100% { transform: rotate(360deg); }
  }
  @keyframes ui-spinner-dash {
    0%   { stroke-dasharray: 1, 200; stroke-dashoffset: 0; }
    50%  { stroke-dasharray: 90, 200; stroke-dashoffset: -35; }
    100% { stroke-dasharray: 90, 200; stroke-dashoffset: -124; }
  }
  .indeterminate svg {
    transform: none;
    animation: ui-spinner-rotate calc(${e.duration.extraLong4} * 1.4) ${e.easing.linear} infinite;
  }
  .indeterminate .arc {
    animation: ui-spinner-dash calc(${e.duration.extraLong4} * 1.4) ${e.easing.standard} infinite;
  }
`;ep("ui-spinner",{props:{value:-1,max:100,size:"",label:""},styles:[z,sp],setup({value:t,max:o,size:n,label:i},a){let r=li(()=>t()<0),s=li(()=>Math.min(Math.max(t(),0),o()||100)),l=li(()=>Ar*(1-s()/(o()||100)));return rp(()=>{n()?a.style.setProperty("--ui-spinner-size",n()):a.style.removeProperty("--ui-spinner-size")}),tp`
      <div part="progress"
           class=${()=>`progress${r()?" indeterminate":""}`}
           role="progressbar"
           aria-label=${()=>i()||null}
           aria-valuemin="0"
           aria-valuemax=${o}
           aria-valuenow=${()=>r()?null:String(s())}>
        ${op`
          <svg viewBox="0 0 44 44" aria-hidden="true">
            <circle class="track" cx="22" cy="22" r="20"></circle>
            <circle class="arc" cx="22" cy="22" r="20"
                    stroke-dasharray=${()=>r()?null:`${Ar}`}
                    stroke-dashoffset=${()=>r()?null:String(l())}></circle>
          </svg>`}
      </div>`}});import{define as lp,html as cp,css as dp,vars as pp,computed as up}from"../core/alacris.js";var to=pp("ui-loading-indicator",{size:"10px",gap:e.space(2),dot:e.color.primary,containedBg:e.color.secondaryContainer,containedPad:e.space(3),containedRadius:e.radius.full}),fp=dp`
  :host { display: inline-flex; vertical-align: middle; }
  .track {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: ${to.gap};
  }
  .contained {
    padding: ${to.containedPad} ${e.space(4)};
    background: ${to.containedBg};
    border-radius: ${to.containedRadius};
  }
  .dot {
    inline-size: ${to.size};
    block-size: ${to.size};
    border-radius: ${e.radius.full};
    background: ${to.dot};
    animation: ui-loading-dot ${e.duration.extraLong2} ${e.easing.standard} infinite;
  }
  .dot:nth-child(2) { animation-delay: calc(${e.duration.short4} * 0.5); }
  .dot:nth-child(3) { animation-delay: ${e.duration.short4}; }
  .dot:nth-child(4) { animation-delay: calc(${e.duration.short4} * 1.5); }
  @keyframes ui-loading-dot {
    0%, 80%, 100% { transform: scale(0.55); opacity: 0.4; }
    40% { transform: scale(1); opacity: 1; }
  }
`;lp("ui-loading-indicator",{props:{variant:"uncontained",label:"Loading"},styles:[z,fp],setup({variant:t,label:o}){let n=up(()=>`track${t()==="contained"?" contained":""}`);return cp`
      <div class=${n} part="track" role="progressbar" aria-busy="true"
           aria-label=${()=>o()||"Loading"}>
        <span class="dot" part="dot" aria-hidden="true"></span>
        <span class="dot" part="dot" aria-hidden="true"></span>
        <span class="dot" part="dot" aria-hidden="true"></span>
        <span class="dot" part="dot" aria-hidden="true"></span>
      </div>`}});import{define as mp,html as gp,css as bp,vars as hp}from"../core/alacris.js";var ci=hp("ui-skeleton",{bg:`color-mix(in srgb, ${e.color.onSurface} 11%, transparent)`,wave:`color-mix(in srgb, ${e.color.onSurface} 7%, transparent)`,radius:e.radius.xs}),$p=bp`
  :host { display: block; }
  .shape {
    position: relative;
    overflow: hidden;
    inline-size: 100%;
    background: ${ci.bg};
  }
  .text {
    block-size: 1em;
    border-radius: ${ci.radius};
    transform: scale(1, 0.6); /* mimic a line of text within its line-height */
    transform-origin: 0 60%;
  }
  .circular {
    border-radius: ${e.radius.full};
    inline-size: 40px;
    block-size: 40px;
  }
  .rectangular { block-size: 1.2em; }

  @keyframes ui-skeleton-pulse {
    0%   { opacity: 1; }
    50%  { opacity: 0.5; }
    100% { opacity: 1; }
  }
  .pulse {
    animation: ui-skeleton-pulse calc(${e.duration.extraLong4} * 2) ${e.easing.standard} infinite;
  }

  @keyframes ui-skeleton-wave {
    0%   { transform: translateX(-100%); }
    100% { transform: translateX(100%); }
  }
  .wave::after {
    content: '';
    position: absolute;
    inset: 0;
    transform: translateX(-100%);
    background: linear-gradient(90deg, transparent, ${ci.wave}, transparent);
    animation: ui-skeleton-wave calc(${e.duration.extraLong4} * 1.6) ${e.easing.linear} infinite;
  }
`;mp("ui-skeleton",{props:{variant:"text",width:"",height:"",animation:"pulse"},styles:[z,$p],setup({variant:t,width:o,height:n,animation:i},a){return a.setAttribute("aria-hidden","true"),gp`<div part="shape" class=${()=>`shape ${t()}${i()!=="none"?` ${i()}`:""}`} style=${()=>({width:o()||null,height:n()||null})}></div>`}});import{define as vp,html as mn,css as yp,vars as xp,effect as kp,onCleanup as wp}from"../core/alacris.js";var oo=xp("ui-snackbar",{bg:e.color.inverseSurface,fg:e.color.inverseOnSurface,actionFg:e.color.inversePrimary,radius:e.radius.xs,minWidth:"288px",maxWidth:"560px",elevation:e.elevation[3]}),zp=yp`
  :host { display: contents; }
  .region {
    position: fixed;
    inset-inline: 0;
    /* Above the home indicator and the on-screen keyboard. */
    inset-block-end: calc(${e.space(4)} + var(--ui-vv-bottom, 0px) + env(safe-area-inset-bottom, 0px));
    z-index: ${e.z.snackbar};
    display: flex;
    justify-content: center;
    padding-left: max(${e.space(4)}, env(safe-area-inset-left, 0px));
    padding-right: max(${e.space(4)}, env(safe-area-inset-right, 0px));
    pointer-events: none;
  }
  .surface {
    pointer-events: auto;
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    min-inline-size: min(${oo.minWidth}, 100%);
    max-inline-size: ${oo.maxWidth};
    min-block-size: 48px;
    padding-block: ${e.space(1)};
    padding-inline: ${e.space(4)} ${e.space(2)};
    background: ${oo.bg};
    color: ${oo.fg};
    border-radius: ${oo.radius};
    box-shadow: ${oo.elevation};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
  }
  .message { flex: 1; padding-block: ${e.space(2)}; }
  .surface:not(.trailing) { padding-inline-end: ${e.space(4)}; }

  .action, .close {
    position: relative;
    isolation: isolate;
    flex: none;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: none;
    background: transparent;
    cursor: pointer;
    border-radius: ${e.radius.full};
  }
  ${X(".action")}
  ${X(".close")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit; background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .action:hover .layer, .close:hover .layer { opacity: ${e.state.hover}; }
  .action:focus-visible .layer, .close:focus-visible .layer { opacity: ${e.state.focus}; }
  .action:active .layer, .close:active .layer { opacity: ${e.state.pressed}; }

  .action {
    block-size: 36px;
    padding-inline: ${e.space(2)};
    color: ${oo.actionFg};
    font: ${e.type.labelLg};
    letter-spacing: ${e.tracking.labelLg};
    white-space: nowrap;
  }
  .close {
    inline-size: 32px;
    block-size: 32px;
    padding: 0;
    color: inherit;
    --ui-icon-size: 18px;
  }
`;vp("ui-snackbar",{props:{open:!1,message:"",action:"",duration:4e3,closeButton:!1},styles:[z,zp],setup({open:t,message:o,action:n,duration:i,closeButton:a},r){let s=p=>r.emit("close",{reason:p});kp(()=>{if(!t())return;let p=i();if(!(p>0))return;let m=setTimeout(()=>s("timeout"),p);return()=>clearTimeout(m)});let l=null,d=p=>{l?.(),l=Ze(p)};return wp(()=>l?.()),mn`${ee(t,()=>mn`
      <div class="region" ref=${d}>
        <div part="surface" role="status" aria-live="polite"
             class=${()=>`surface${n()||a()?" trailing":""}`}>
          <span class="message" part="message">${o}</span>
          ${()=>n()?mn`<button class="action" part="action" type="button"
                        @click=${()=>{r.emit("action"),s("action")}}
                        ref=${p=>G(p)}>
                    <span class="layer" aria-hidden="true"></span>${n}
                  </button>`:null}
          ${()=>a()?mn`<button class="close" part="close" type="button" aria-label="Dismiss"
                        @click=${()=>s("close")}
                        ref=${p=>G(p,{centered:!0})}>
                    <span class="layer" aria-hidden="true"></span>
                    <ui-icon name="close"></ui-icon>
                  </button>`:null}
        </div>
      </div>`,{enter:O.slideInUp,exit:O.slideOutDown,exitDuration:"short4",target:".surface",onEntered:()=>r.emit("opened"),onExited:()=>{l?.(),l=null,r.emit("closed")}})}`}});var St=null,ot=null,Io=[];function Sp(){return(!St||!St.isConnected)&&(St=document.createElement("ui-snackbar"),St.addEventListener("close",t=>{ot&&!ot.reason&&(ot.reason=t.detail?.reason??"close"),St.open=!1}),St.addEventListener("action",()=>ot?.onAction?.()),St.addEventListener("closed",()=>{let t=ot;ot=null,t?.resolve({reason:t.reason??"close"}),Fr()}),document.body.append(St)),St}function Fr(){if(ot||!Io.length)return;ot=Io.shift();let t=Sp();t.message=ot.message,t.action=ot.action,t.duration=ot.duration,t.closeButton=ot.closeButton,t.open=!0}function Mp(t,{action:o="",duration:n=4e3,closeButton:i=!1,onAction:a}={}){let r,s=new Promise(d=>{r=d}),l={message:t,action:o,duration:n,closeButton:i,resolve:r,onAction:a,reason:null};return Io.push(l),Fr(),{closed:s,close(){if(ot===l)l.reason??="method",St.open=!1;else{let d=Io.indexOf(l);d>-1&&(Io.splice(d,1),l.resolve({reason:"method"}))}}}}import{define as Cp,html as Dr,css as Lp,vars as Vp,effect as Ep,onCleanup as Ap}from"../core/alacris.js";var Fp=Vp("ui-backdrop",{bg:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),Dp=Lp`
  :host { display: contents; }
  .scrim {
    position: fixed;
    inset: 0;
    z-index: ${e.z.modal};
    background: ${Fp.bg};
  }
  .invisible { background: transparent; }
`;Cp("ui-backdrop",{props:{open:!1,invisible:!1},styles:[z,Dp],setup({open:t,invisible:o},n){let i=null;return Ep(()=>{t()?i||(i=et()):(i?.(),i=null)}),Ap(()=>i?.()),Dr`${ee(t,()=>Dr`
      <div part="scrim" aria-hidden="true"
           class=${()=>`scrim${o()?" invisible":""}`}
           @click=${()=>n.emit("close",{reason:"scrim"})}></div>`,{enter:O.fadeIn,exit:O.fadeOut,exitDuration:"short3"})}`}});import{define as Hp,html as di,css as Bp,vars as Pp,effect as Rp,onCleanup as Tp,signal as Ip}from"../core/alacris.js";var ht=Pp("ui-sheet",{bg:e.color.surfaceContainerLow,fg:e.color.onSurface,radius:e.radius.xl,width:"min(640px, 100%)",handle:e.color.outline,scrim:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),Op=Bp`
  :host { display: contents; }
  ${$t(".overlay")}
  .overlay {
    z-index: ${e.z.modal};
    display: flex;
    align-items: flex-end;
    justify-content: center;
    /* Inset-sized (the visible viewport, not 100vh). The 72px top gap is the
       Material sheet margin; the bottom stops above the on-screen keyboard. */
    padding-top: calc(var(--ui-vv-top, 0px) + 72px + env(safe-area-inset-top, 0px));
    padding-bottom: var(--ui-vv-bottom, 0px);
  }
  .overlay:popover-open {
    display: flex;
  }
  /* With the keyboard up the 72px top margin is room the sheet needs. */
  .overlay[data-keyboard] {
    padding-top: calc(var(--ui-vv-top, 0px) + env(safe-area-inset-top, 0px));
  }
  .scrim { position: absolute; inset: 0; background: ${ht.scrim}; }
  .surface {
    position: relative;
    display: flex;
    flex-direction: column;
    inline-size: ${ht.width};
    max-block-size: 100%;
    min-block-size: 0;
    /* The panel runs under the home indicator; its content stops above it. */
    padding-bottom: env(safe-area-inset-bottom, 0px);
    padding-left: env(safe-area-inset-left, 0px);
    padding-right: env(safe-area-inset-right, 0px);
    background: ${ht.bg};
    color: ${ht.fg};
    border-start-start-radius: ${ht.radius};
    border-start-end-radius: ${ht.radius};
    box-shadow: ${e.elevation[3]};
    touch-action: pan-x;
  }
  .handle {
    flex: none;
    inline-size: 32px;
    block-size: 4px;
    margin: ${e.space(4)} auto ${e.space(2)};
    border-radius: ${e.radius.full};
    background: ${ht.handle};
    cursor: grab;
    touch-action: none;
  }
  .headline {
    flex: none;
    padding-inline: ${e.space(6)};
    padding-block-end: ${e.space(2)};
    font: ${e.type.titleLg};
    letter-spacing: ${e.tracking.titleLg};
    user-select: none;
  }
  .headline:not(.has) { display: none; }
  /* Only the body scrolls, so the headline and actions stay on screen. */
  .body {
    flex: 1 1 auto;
    min-block-size: 0;
    overflow: auto;
    overscroll-behavior: contain;
    padding: ${e.space(2)} ${e.space(6)} ${e.space(6)};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${e.color.onSurfaceVariant};
  }
  .actions {
    flex: none;
    display: flex;
    justify-content: flex-end;
    gap: ${e.space(2)};
    padding: ${e.space(2)} ${e.space(4)} ${e.space(4)};
  }
  .actions:not(.has) { display: none; }

  .std {
    display: grid;
    grid-template-rows: 0fr;
    background: ${ht.bg};
    color: ${ht.fg};
    border-start-start-radius: ${ht.radius};
    border-start-end-radius: ${ht.radius};
    overflow: hidden;
    transition: grid-template-rows ${e.duration.medium2} ${e.easing.emphasized};
  }
  .std.open { grid-template-rows: 1fr; }
  .std-inner { min-block-size: 0; overflow: hidden; }
`;Hp("ui-sheet",{props:{open:!1,variant:"modal",persistent:!1,swipable:!0,label:""},styles:[z,Op],setup({open:t,variant:o,persistent:n,swipable:i,label:a},r){let s=null,l=null,d=null,c=null,p=null,m=Ip(!1),g=$=>{$!=="method"&&n()||r.emit("close",{reason:$})},f=$=>{$.key==="Escape"&&g("esc")},u=!1,C=null;Rp(()=>{t()&&o()!=="standard"?(u=!1,C=document.activeElement,document.addEventListener("keydown",f,!0),l=et(),queueMicrotask(()=>{t()&&!s&&(s=ut(r,{restore:C}))})):(document.removeEventListener("keydown",f,!0),s?.(),s=null,C=null,l?.(),l=null,d?.isConnected&&!u&&ie(d,O.sheetOut,{duration:"short4",easing:"emphasizedAccelerate"}))}),Tp(()=>{document.removeEventListener("keydown",f,!0),s?.(),l?.(),p?.destroy(),B?.()});let h=($,A)=>{let v=()=>A($.assignedElements().length>0);$.addEventListener("slotchange",v),v()},D=$=>{d=$,pt(ie($,O.sheetIn,{duration:"medium2",easing:"emphasizedDecelerate"})),p?.destroy(),p=At($,{axis:"y",threshold:8,filter(A){if(!i()||n()||o()==="standard")return!1;let v=$.querySelector(".body");return!(v&&v.contains(A.target)&&v.scrollTop>0)},onStart(){$.getAnimations?.()?.forEach(A=>A.cancel()),$.style.transition="none"},onMove({dy:A}){if(A<0){let v=Ge(A,.2);$.style.transform=`translateY(${v}px)`,c&&(c.style.opacity="1")}else{$.style.transform=`translateY(${A}px)`;let v=$.offsetHeight||300,S=Math.min(1,Math.max(0,A/v));c&&(c.style.opacity=String(1-S*.7))}},onEnd({dy:A,vy:v,cancelled:S}){let y=$.offsetHeight||300;if(!S&&(v>.4||A>y*.35)){u=!0;let q=Math.max(0,y-A),w=Math.min(300,Math.max(120,Math.round(q/Math.max(v,.8))));c&&ie(c,O.fadeOut,{duration:w,easing:"emphasizedAccelerate"}),ie($,[{transform:$.style.transform||`translateY(${A}px)`},{transform:"translateY(100%)"}],{duration:w,easing:"emphasizedAccelerate",fill:"forwards"}),g("swipe")}else{if(c){let w=ie(c,[{opacity:c.style.opacity||"0.5"},{opacity:1}],{duration:"short4",easing:"emphasizedDecelerate"});w.finished.then(()=>{try{w.cancel()}catch{}c&&(c.style.opacity="")})}let q=ie($,[{transform:$.style.transform||`translateY(${A}px)`},{transform:"translateY(0)"}],{duration:"short4",easing:"emphasizedDecelerate"});q.finished.then(()=>{try{q.cancel()}catch{}$&&($.style.transform="")})}}})},B=null,L=$=>{B?.(),B=Ze($,r),queueMicrotask(()=>{try{$.isConnected&&$.showPopover?.()}catch{}})};return di`
      ${()=>o()==="standard"?di`<div class=${()=>`std${t()?" open":""}`} ?inert=${()=>!t()} part="surface" role="region"
                      aria-label=${()=>a()||"Sheet"}>
              <div class="std-inner">
                <div class="handle" part="handle" aria-hidden="true"></div>
                <div class="body" part="body"><slot></slot></div>
              </div>
            </div>`:null}
      ${ee(()=>t()&&o()!=="standard",()=>di`
      <div class="overlay" popover="manual" ref=${L}>
        <div class="scrim" part="scrim" aria-hidden="true"
             ref=${$=>{c=$}}
             @click=${()=>g("scrim")}></div>
        <div class="surface" part="surface" role="dialog" aria-modal="true"
             aria-labelledby=${()=>m()?"headline":null}
             aria-label=${()=>m()?null:a()||"Sheet"}
             tabindex="-1"
             ref=${D}>
          <div class="handle" part="handle" aria-hidden="true"></div>
          <div class="headline" part="headline" id="headline"
               ref=${$=>h($.querySelector("slot"),A=>{m.set(A),$.classList.toggle("has",A)})}>
            <slot name="headline"></slot>
          </div>
          <div class="body" part="body"><slot></slot></div>
          <div class="actions" part="actions"
               ref=${$=>h($.querySelector("slot"),A=>$.classList.toggle("has",A))}>
            <slot name="actions"></slot>
          </div>
        </div>
      </div>`,{enter:O.fadeIn,exit:O.fadeOut,exitDuration:"short4",onEntered:()=>r.emit("opened"),onExited:()=>{p?.destroy(),B?.(),B=null,r.emit("closed")}})}`}});import{define as qp,html as pi,css as Np,vars as Wp,effect as Hr,onCleanup as jp,signal as _p}from"../core/alacris.js";var ct=Wp("ui-side-sheet",{bg:e.color.surfaceContainerLow,fg:e.color.onSurface,width:"min(400px, 90vw)",radius:e.radius.lg,scrim:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),Up=Np`
  :host { display: contents; }
  ${$t(".overlay")}
  .overlay {
    z-index: ${e.z.modal};
    display: block;
  }
  .overlay:popover-open {
    display: block;
  }
  .scrim { position: absolute; inset: 0; background: ${ct.scrim}; }
  /* Full height of the visible viewport (the overlay is inset-sized, not
     100vh), stopping above the on-screen keyboard. */
  .surface {
    position: absolute;
    inset-block-start: var(--ui-vv-top, 0px);
    inset-block-end: var(--ui-vv-bottom, 0px);
    display: flex;
    flex-direction: column;
    inline-size: ${ct.width};
    max-inline-size: 100%;
    padding-top: env(safe-area-inset-top, 0px);
    padding-bottom: env(safe-area-inset-bottom, 0px);
    background: ${ct.bg};
    color: ${ct.fg};
    box-shadow: ${e.elevation[1]};
    touch-action: pan-y;
  }
  .surface.left { padding-left: env(safe-area-inset-left, 0px); }
  .surface.right { padding-right: env(safe-area-inset-right, 0px); }
  .surface.start {
    inset-inline-start: 0;
    border-start-end-radius: ${ct.radius};
    border-end-end-radius: ${ct.radius};
  }
  .surface.end {
    inset-inline-end: 0;
    border-start-start-radius: ${ct.radius};
    border-end-start-radius: ${ct.radius};
  }
  .header {
    flex: none;
    display: flex;
    align-items: center;
    gap: ${e.space(1)};
    min-block-size: 64px;
    padding-inline: ${e.space(4)} ${e.space(2)};
    user-select: none;
  }
  .headline {
    flex: 1;
    font: ${e.type.titleLg};
    letter-spacing: ${e.tracking.titleLg};
  }
  .body {
    flex: 1;
    min-block-size: 0;
    overflow: auto;
    overscroll-behavior: contain;
    padding: ${e.space(2)} ${e.space(6)} ${e.space(6)};
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${e.color.onSurfaceVariant};
  }
  .actions {
    flex: none;
    display: flex;
    justify-content: flex-end;
    gap: ${e.space(2)};
    padding: ${e.space(2)} ${e.space(4)} ${e.space(4)};
  }
  .actions:not(.has) { display: none; }

  .std {
    display: block;
    /* The host is display: contents, so this panel is the flex item when the
       sheet sits in a row: it must keep its width, not shrink to nothing. */
    flex: none;
    block-size: 100%;
    inline-size: 0;
    overflow: hidden;
    background: ${ct.bg};
    color: ${ct.fg};
    transition: inline-size ${e.duration.medium2} ${e.easing.emphasized};
  }
  .std.open { inline-size: ${ct.width}; }
  .std-inner {
    display: flex;
    flex-direction: column;
    inline-size: ${ct.width};
    block-size: 100%;
  }
`;qp("ui-side-sheet",{props:{open:!1,variant:"modal",anchor:"end",persistent:!1,swipable:!0,label:""},styles:[z,Up],setup({open:t,variant:o,anchor:n,persistent:i,swipable:a,label:r},s){let l=null,d=null,c=null,p=null,m=null,g=_p(!1),f=y=>{y!=="method"&&i()||s.emit("close",{reason:y})},u=()=>No(s,n.peek())==="right",C=()=>u()?O.slideInRight:O.slideInLeft,h=()=>u()?O.slideOutRight:O.slideOutLeft,D=y=>{y.key==="Escape"&&f("esc")},B=!1,L=null;Hr(()=>{t()&&o()!=="standard"?(B=!1,L=document.activeElement,document.addEventListener("keydown",D,!0),d=et(),queueMicrotask(()=>{t()&&!l&&(l=ut(s,{restore:L}))})):(document.removeEventListener("keydown",D,!0),l?.(),l=null,L=null,d?.(),d=null)}),Hr(()=>{!t()&&c?.isConnected&&!B&&ie(c,h(),{duration:"short4",easing:"emphasizedAccelerate"})}),jp(()=>{document.removeEventListener("keydown",D,!0),l?.(),d?.(),m?.destroy(),A?.()});let V=y=>{c=y,pt(ie(y,C(),{duration:"medium2",easing:"emphasizedDecelerate"})),m?.destroy(),m=At(y,{axis:"x",threshold:8,filter(P){return!(!a()||i()||o()==="standard")},onStart(){y.getAnimations?.()?.forEach(P=>P.cancel()),y.style.transition="none"},onMove({dx:P}){let q=u(),w=P;q?P<0&&(w=Ge(P,.2)):P>0&&(w=Ge(P,.2)),y.style.transform=`translateX(${w}px)`;let N=y.offsetWidth||300,_=Math.min(1,Math.max(0,Math.abs(w)/N));p&&(p.style.opacity=String(1-_*.7))},onEnd({dx:P,vx:q,cancelled:w}){let N=u(),_=y.offsetWidth||300,H=N?q>.4||P>_*.35:q<-.4||P<-_*.35;if(!w&&H){B=!0;let K=N?"translateX(100%)":"translateX(-100%)",J=Math.max(0,_-Math.abs(P)),Y=Math.min(300,Math.max(120,Math.round(J/Math.max(Math.abs(q),.8))));p&&ie(p,O.fadeOut,{duration:Y,easing:"emphasizedAccelerate"}),ie(y,[{transform:y.style.transform||`translateX(${P}px)`},{transform:K}],{duration:Y,easing:"emphasizedAccelerate",fill:"forwards"}),f("swipe")}else{if(p){let J=ie(p,[{opacity:p.style.opacity||"0.5"},{opacity:1}],{duration:"short4",easing:"emphasizedDecelerate"});J.finished.then(()=>{try{J.cancel()}catch{}p&&(p.style.opacity="")})}let K=ie(y,[{transform:y.style.transform||`translateX(${P}px)`},{transform:"translateX(0)"}],{duration:"short4",easing:"emphasizedDecelerate"});K.finished.then(()=>{try{K.cancel()}catch{}y&&(y.style.transform="")})}}})},$=(y,P)=>{let q=()=>P(y.assignedElements().length>0);y.addEventListener("slotchange",q),q()},A=null,v=y=>{A?.(),A=Ze(y,s),queueMicrotask(()=>{try{y.isConnected&&y.showPopover?.()}catch{}})};return pi`
      ${()=>o()==="standard"?pi`<aside class=${()=>`std ${n()}${t()?" open":""}`} ?inert=${()=>!t()} part="surface"
                        role="region"
                        aria-labelledby=${()=>g()?"headline":null}
                        aria-label=${()=>g()?null:r()||"Side sheet"}>
              <div class="std-inner">
                <div class="header">
                  <div class="headline" part="headline" id="headline"
                       ref=${y=>$(y.querySelector("slot"),P=>g.set(P))}>
                    <slot name="headline"></slot>
                  </div>
                  <ui-icon-button icon="close" label="Close" @click=${()=>f("method")}></ui-icon-button>
                </div>
                <div class="body" part="body"><slot></slot></div>
                <div class="actions" part="actions"
                     ref=${y=>$(y.querySelector("slot"),P=>y.classList.toggle("has",P))}>
                  <slot name="actions"></slot>
                </div>
              </div>
            </aside>`:null}
      ${ee(()=>t()&&o()!=="standard",()=>pi`
      <div class="overlay" popover="manual" ref=${v}>
        <div class="scrim" part="scrim" aria-hidden="true"
             ref=${y=>{p=y}}
             @click=${()=>f("scrim")}></div>
        <div class=${()=>`surface ${n()} ${u()?"right":"left"}`} part="surface" role="dialog" aria-modal="true"
               aria-labelledby=${()=>g()?"headline":null}
               aria-label=${()=>g()?null:r()||"Side sheet"}
               tabindex="-1" ref=${V}>
          <div class="header">
            <div class="headline" part="headline" id="headline"
                 ref=${y=>$(y.querySelector("slot"),P=>g.set(P))}>
              <slot name="headline"></slot>
            </div>
            <ui-icon-button icon="close" label="Close" @click=${()=>f("method")}></ui-icon-button>
          </div>
          <div class="body" part="body"><slot></slot></div>
          <div class="actions" part="actions"
               ref=${y=>$(y.querySelector("slot"),P=>y.classList.toggle("has",P))}>
            <slot name="actions"></slot>
          </div>
        </div>
      </div>`,{enter:O.fadeIn,exit:O.fadeOut,exitDuration:"short4",onEntered:()=>s.emit("opened"),onExited:()=>{m?.destroy(),A?.(),A=null,s.emit("closed")}})}`}});import{define as Kp,html as Xp,css as Yp,vars as Gp,computed as Jp}from"../core/alacris.js";var ho=Gp("ui-card",{radius:e.radius.md,bg:e.color.surfaceContainerLow,fg:e.color.onSurface,filledBg:e.color.surfaceContainerHighest,outlineColor:e.color.outlineVariant,padding:e.space(4)}),Qp=Yp`
  :host { display: block; }
  .container {
    position: relative;
    isolation: isolate;
    display: flex;
    flex-direction: column;
    border-radius: ${ho.radius};
    color: ${ho.fg};
    overflow: hidden;
    transition: box-shadow ${e.duration.short4} ${e.easing.standard};
  }
  .elevated { background: ${ho.bg}; box-shadow: ${e.elevation[1]}; }
  .filled { background: ${ho.filledBg}; }
  .outlined { background: ${e.color.surface}; border: 1px solid ${ho.outlineColor}; }
  .body { padding: ${ho.padding}; }
  .interactive { cursor: pointer; }
  ${X(".interactive")}
  .interactive .layer {
    position: absolute; inset: 0; z-index: 1;
    background: currentColor; opacity: 0; pointer-events: none;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .interactive:hover .layer { opacity: ${e.state.hover}; }
  .interactive:focus-visible .layer { opacity: ${e.state.focus}; }
  .interactive:active .layer { opacity: ${e.state.pressed}; }
  .interactive.elevated:hover { box-shadow: ${e.elevation[2]}; }
  .interactive.elevated:active { box-shadow: ${e.elevation[1]}; }
  .interactive.outlined:hover, .interactive.filled:hover { box-shadow: ${e.elevation[1]}; }
  .interactive.outlined:active, .interactive.filled:active { box-shadow: none; }
`;Kp("ui-card",{props:{variant:"elevated",interactive:!1},styles:[z,Qp],setup({variant:t,interactive:o},n){let i=Jp(()=>`container ${t()}${o()?" interactive":""}`),a=()=>o()&&n.emit("action");return Xp`
      <div part="container" class=${i}
           role=${()=>o()?"button":null}
           tabindex=${()=>o()?"0":null}
           @click=${a} @keydown=${s=>{o()&&(s.key==="Enter"||s.key===" ")&&(s.preventDefault(),a())}}
           ref=${s=>G(s,{disabled:()=>!o()})}>
        <span class="layer" aria-hidden="true"></span>
        <slot name="media"></slot>
        <div class="body" part="body"><slot></slot></div>
      </div>`}});import{define as Zp,html as Br,css as eu,vars as tu,effect as ou,onCleanup as nu,signal as iu}from"../core/alacris.js";var $o=tu("ui-dialog",{bg:e.color.surfaceContainerHigh,fg:e.color.onSurface,headlineFg:e.color.onSurface,radius:e.radius.xl,width:"min(560px, calc(100vw - 48px))",scrim:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),ru=eu`
  :host { display: contents; }
  ${$t(".overlay")}
  .overlay {
    z-index: ${e.z.modal};
    display: flex;
    align-items: center;
    justify-content: center;
    /* The overlay is sized by its insets (the visible viewport, not 100vh);
       the padding keeps the surface clear of the keyboard and screen cutouts. */
    ${Wo("24px")}
  }
  .overlay:popover-open {
    display: flex;
  }
  /* With the keyboard up every pixel counts: keep only a small margin. */
  .overlay[data-keyboard] {
    padding-top: calc(var(--ui-vv-top, 0px) + max(8px, env(safe-area-inset-top, 0px)));
    padding-bottom: calc(var(--ui-vv-bottom, 0px) + 8px);
  }
  .scrim { position: absolute; inset: 0; background: ${$o.scrim}; }
  .surface {
    position: relative;
    display: flex;
    flex-direction: column;
    inline-size: ${$o.width};
    max-inline-size: 100%;
    max-block-size: 100%;
    min-block-size: 0;
    /* Last resort on a tiny visible area (landscape phone + keyboard): when
       even headline + actions do not fit, the whole surface scrolls so the
       actions are still reachable. Normally only the body scrolls. */
    overflow: auto;
    overscroll-behavior: contain;
    background: ${$o.bg};
    color: ${$o.fg};
    border-radius: ${$o.radius};
    box-shadow: ${e.elevation[3]};
    padding: ${e.space(6)};
    gap: ${e.space(4)};
  }
  .headline {
    flex: none;
    font: ${e.type.headlineSm};
    letter-spacing: ${e.tracking.headlineSm};
    color: ${$o.headlineFg};
  }
  .headline:not(.has) { display: none; }
  /* Only the body scrolls, so the headline and actions stay on screen. */
  .body {
    flex: 1 1 auto;
    min-block-size: 0;
    overflow: auto;
    overscroll-behavior: contain;
    font: ${e.type.bodyMd};
    letter-spacing: ${e.tracking.bodyMd};
    color: ${e.color.onSurfaceVariant};
  }
  .actions {
    flex: none;
    display: flex;
    justify-content: flex-end;
    gap: ${e.space(2)};
  }
  .actions:not(.has) { display: none; }
`;Zp("ui-dialog",{props:{open:!1,persistent:!1,label:""},styles:[z,ru],setup({open:t,persistent:o,label:n},i){let a=null,r=null,s=null,l=iu(!1),d=h=>{h!=="method"&&o()||i.emit("close",{reason:h})},c=h=>{h.key==="Escape"&&d("esc")},p=null;ou(()=>{t()?(p=document.activeElement,document.addEventListener("keydown",c,!0),r=et(),queueMicrotask(()=>{t()&&!a&&(a=ut(i,{restore:p}))})):(document.removeEventListener("keydown",c,!0),a?.(),a=null,p=null,r?.(),r=null,s?.isConnected&&ie(s,O.scaleOut,{duration:"short4",easing:"emphasizedAccelerate"}))}),nu(()=>{document.removeEventListener("keydown",c,!0),a?.(),r?.(),f?.()});let m=(h,D)=>{let B=()=>D(h.assignedElements().length>0);h.addEventListener("slotchange",B),B()},g=h=>{s=h,pt(ie(h,O.scaleIn,{duration:"medium2",easing:"emphasizedDecelerate"}))},f=null,u=h=>{f?.(),f=Ze(h,i),queueMicrotask(()=>{try{h.isConnected&&h.showPopover?.()}catch{}})};return Br`${ee(t,()=>Br`
      <div class="overlay" popover="manual" ref=${u}>
        <div class="scrim" part="scrim" aria-hidden="true" @click=${()=>d("scrim")}></div>
        <div class="surface" part="surface" role="dialog" aria-modal="true"
             aria-labelledby=${()=>l()?"headline":null}
             aria-label=${()=>l()?null:n()||"Dialog"}
             tabindex="-1" ref=${g}>
          <div class="headline" part="headline" id="headline"
               ref=${h=>m(h.querySelector("slot"),D=>{l.set(D),h.classList.toggle("has",D)})}>
            <slot name="headline"></slot>
          </div>
          <div class="body" part="body"><slot></slot></div>
          <div class="actions" part="actions"
               ref=${h=>m(h.querySelector("slot"),D=>h.classList.toggle("has",D))}>
            <slot name="actions"></slot>
          </div>
        </div>
      </div>`,{enter:O.fadeIn,exit:O.fadeOut,exitDuration:"short4",onEntered:()=>i.emit("opened"),onExited:()=>{f?.(),f=null,i.emit("closed")}})}`}});import{define as gu,html as bu,css as hu,vars as $u,signal as fi,effect as mi,onCleanup as Ir}from"../core/alacris.js";import{define as au,html as Pr,css as su,vars as lu,effect as Rr}from"../core/alacris.js";var no=lu("ui-tab",{height:"48px",padInline:e.space(4),gap:e.space(2),font:e.type.titleSm,tracking:e.tracking.titleSm,fg:e.color.onSurfaceVariant,selectedFg:e.color.primary}),cu=su`
  :host {
    display: inline-flex;
    outline: none;
  }
  :host([aria-disabled="true"]) { pointer-events: none; }
  ${X(":host")}
  :host(:focus-visible) { outline-offset: -2px; }
  .control {
    position: relative;
    isolation: isolate;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: ${no.gap};
    inline-size: 100%;
    block-size: calc(${no.height} + var(--ui-density, 0) * 4px);
    padding-inline: ${no.padInline};
    font: ${no.font};
    letter-spacing: ${no.tracking};
    color: ${no.fg};
    cursor: pointer;
    user-select: none;
    white-space: nowrap;
    transition: color ${e.duration.short4} ${e.easing.standard};
    --ui-icon-size: 1.5rem;
  }
  .inner {
    display: inline-flex;
    align-items: center;
    gap: inherit;
  }
  .selected { color: ${no.selectedFg}; }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  :host(:focus-visible) .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }
  :host([aria-disabled="true"]) .control {
    cursor: default;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
`;au("ui-tab",{props:{value:"",icon:"",disabled:!1,selected:!1},styles:[z,cu],setup({value:t,icon:o,disabled:n,selected:i},a){a.setAttribute("role","tab"),Rr(()=>a.setAttribute("aria-selected",i()?"true":"false")),Rr(()=>{n()?a.setAttribute("aria-disabled","true"):a.removeAttribute("aria-disabled")});let r=()=>{n()||a.emit("ui-tab-select",{value:t()})};return a.addEventListener("click",r),a.addEventListener("keydown",s=>{(s.key==="Enter"||s.key===" ")&&(s.preventDefault(),r())}),Pr`
      <div part="control" class=${()=>`control${i()?" selected":""}`}
           ref=${s=>G(s,{disabled:n})}>
        <span class="layer" aria-hidden="true"></span>
        <span class="inner">
          ${()=>o()?Pr`<ui-icon name=${o}></ui-icon>`:null}
          <slot></slot>
        </span>
      </div>`}});import{define as du,html as Tr,css as pu,vars as uu,effect as fu}from"../core/alacris.js";var ui=uu("ui-tab-panel",{fg:e.color.onSurface,font:e.type.bodyMd,padBlock:e.space(4)}),mu=pu`
  :host { display: block; }
  .body {
    color: ${ui.fg};
    font: ${ui.font};
    padding-block: ${ui.padBlock};
  }
`;du("ui-tab-panel",{props:{value:"",active:!1},styles:[z,mu],setup({value:t,active:o},n){return n.setAttribute("role","tabpanel"),n.tabIndex=0,fu(()=>{o()?n.removeAttribute("hidden"):n.setAttribute("hidden","")}),Tr`${()=>o()?Tr`<div class="body"
                    ref=${i=>ie(i,O.fadeIn,{duration:"short4",easing:"standard"})}>
            <slot></slot>
          </div>`:null}`}});var Oo=$u("ui-tabs",{indicator:e.color.primary,indicatorHeight:"3px",divider:e.color.outlineVariant}),vu=hu`
  :host { display: block; position: relative; }
  .tablist {
    position: relative;
    display: flex;
    align-items: stretch;
    border-block-end: 1px solid ${Oo.divider};
    /* Too many tabs scroll inside the bar rather than overflowing the page. */
    overflow-x: auto;
    overflow-y: hidden;
    overscroll-behavior-x: contain;
    scrollbar-width: none;
  }
  .tablist::-webkit-scrollbar { display: none; }
  /* A tab keeps its natural width; the bar scrolls instead of squeezing it. */
  ::slotted(ui-tab) { flex: none; }
  .indicator {
    position: absolute;
    inset-block-end: 0;
    /* Physical on purpose: the indicator is moved by the selected tab's
       physical x offset (translateX), so it is anchored at the left edge in
       both directions. */
    left: 0;
    block-size: ${Oo.indicatorHeight};
    background: ${Oo.indicator};
    border-start-start-radius: ${Oo.indicatorHeight};
    border-start-end-radius: ${Oo.indicatorHeight};
    pointer-events: none;
    transition: transform ${e.duration.medium2} ${e.easing.emphasized},
                width ${e.duration.medium2} ${e.easing.emphasized},
                opacity ${e.duration.short2} ${e.easing.standard};
  }
  .secondary .indicator {
    block-size: 2px;
    border-radius: 0;
    background: ${e.color.onSurface};
  }
`,yu=0;gu("ui-tabs",{props:{value:"",variant:"primary",label:""},styles:[z,vu],setup({value:t,variant:o,label:n},i){let a=++yu,r=0,s=fi(0),l=()=>s.update(V=>V+1),d=()=>[...i.querySelectorAll("ui-tab")],c=()=>[...i.querySelectorAll("ui-tab-panel")],p=V=>{V===void 0||V===t.peek()||(t.set(V),i.emit("change",{value:V}))};i.addEventListener("ui-tab-select",V=>{V.stopPropagation(),p(V.detail.value)});let m=Oe(i,{selector:"ui-tab",orientation:"horizontal",skip:V=>V.disabled,onMove:V=>p(V.value)});Ir(()=>m.destroy()),mi(()=>{let V=t();s();let $=d(),A=c(),v=!1;for(let S of $){let y=S.value===V;S.selected=y,S.tabIndex=y&&!S.disabled?0:-1,y&&!S.disabled&&(v=!0),S.id||(S.id=`ui-tab-${a}-${++r}`)}if(!v){let S=$.find(y=>!y.disabled);S&&(S.tabIndex=0)}for(let S of A){S.active=S.value===V,S.id||(S.id=`ui-tab-panel-${a}-${++r}`);let y=S.value===void 0?null:$.find(P=>P.value===S.value);y&&(y.setAttribute("aria-controls",S.id),S.setAttribute("aria-labelledby",y.id))}});let g=fi(0),f=fi(0),u=null,C=()=>{let V=d().find(S=>S.selected);if(!V||!u){f.set(0);return}let $=o.peek()==="primary"&&V.shadowRoot?.querySelector(".inner")||V,A=u.getBoundingClientRect(),v=$.getBoundingClientRect();if(!v.width){f.set(0);return}g.set(v.left-A.left+(u.scrollLeft||0)),f.set(v.width)},h=()=>{let V=d().find(S=>S.selected);if(!V||!u||u.scrollWidth<=u.clientWidth)return;let $=u.getBoundingClientRect(),A=V.getBoundingClientRect(),v=A.left<$.left?A.left-$.left:A.right>$.right?A.right-$.right:0;v&&u.scrollBy?.({left:v,behavior:"auto"})},D=typeof ResizeObserver=="function"?new ResizeObserver(()=>C()):null,B=[],L=()=>{if(D){for(let V of B)D.unobserve(V);B=[u,...d()].filter(Boolean);for(let V of B)D.observe(V)}};return Ir(()=>D?.disconnect()),mi(()=>{t(),s(),queueMicrotask(()=>{L(),h(),C()})}),mi(()=>(window.addEventListener("resize",C,{passive:!0}),()=>window.removeEventListener("resize",C))),bu`
      <div class=${()=>`tablist ${o()}`} part="tablist" role="tablist" aria-label=${()=>n()||null}
           ref=${V=>u=V}>
        <slot @slotchange=${l}></slot>
        <span class="indicator" part="indicator" aria-hidden="true"
              style=${()=>({transform:`translateX(${g()}px)`,width:`${f()}px`,opacity:f()?"1":"0"})}></span>
      </div>
      <slot name="panels" @slotchange=${l}></slot>`}});import{define as xu,html as gi,css as ku,vars as wu,effect as Or,onCleanup as zu}from"../core/alacris.js";var Le=wu("ui-drawer",{bg:e.color.surfaceContainerLow,stdBg:e.color.surface,fg:e.color.onSurface,width:"min(360px, 80vw)",radius:e.radius.lg,pad:e.space(3),scrim:`color-mix(in srgb, ${e.color.scrim} 32%, transparent)`}),Su=ku`
  :host { display: block; inline-size: fit-content; }
  ${$t(".overlay")}
  .overlay {
    z-index: ${e.z.drawer};
    display: block;
  }
  .overlay:popover-open {
    display: block;
  }
  .scrim { position: absolute; inset: 0; background: ${Le.scrim}; }
  /* Full height of the visible viewport (the overlay is inset-sized, not
     100vh), stopping above the on-screen keyboard. The content scrolls; the
     footer slot stays pinned and reachable. */
  .surface {
    position: absolute;
    inset-block-start: var(--ui-vv-top, 0px);
    inset-block-end: var(--ui-vv-bottom, 0px);
    display: flex;
    flex-direction: column;
    inline-size: ${Le.width};
    max-inline-size: 100%;
    background: ${Le.bg};
    color: ${Le.fg};
    padding: ${Le.pad};
    padding-top: max(${Le.pad}, env(safe-area-inset-top, 0px));
    padding-bottom: max(${Le.pad}, env(safe-area-inset-bottom, 0px));
    overflow: hidden;
    box-shadow: ${e.elevation[1]};
    touch-action: pan-y;
  }
  .surface.left { padding-left: max(${Le.pad}, env(safe-area-inset-left, 0px)); }
  .surface.right { padding-right: max(${Le.pad}, env(safe-area-inset-right, 0px)); }
  .content {
    flex: 1 1 auto;
    min-block-size: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
  }
  .footer { flex: none; }
  .footer:not(.has) { display: none; }
  .surface.start {
    inset-inline-start: 0;
    border-start-end-radius: ${Le.radius};
    border-end-end-radius: ${Le.radius};
  }
  .surface.end {
    inset-inline-end: 0;
    border-start-start-radius: ${Le.radius};
    border-end-start-radius: ${Le.radius};
  }
  .std {
    inline-size: 0;
    block-size: 100%;
    overflow: hidden;
    background: ${Le.stdBg};
    color: ${Le.fg};
    transition: inline-size ${e.duration.medium2} ${e.easing.emphasized};
  }
  .std.open { inline-size: ${Le.width}; }
  .std.start {
    border-start-end-radius: ${Le.radius};
    border-end-end-radius: ${Le.radius};
  }
  .std.end {
    border-start-start-radius: ${Le.radius};
    border-end-start-radius: ${Le.radius};
  }
  /* Fill the drawer's height; the content scrolls when taller (like the modal
     surface) and slotted content can size itself to 100%. The footer stays
     pinned. */
  .std .inner {
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    padding: ${Le.pad};
    inline-size: ${Le.width};
    block-size: 100%;
  }
`;xu("ui-drawer",{props:{open:!1,variant:"modal",anchor:"start",persistent:!1,swipable:!0,label:""},styles:[z,Su],setup({open:t,variant:o,anchor:n,persistent:i,swipable:a,label:r},s){let l=null,d=null,c=null,p=null,m=null,g=S=>{S!=="method"&&i()||s.emit("close",{reason:S})},f=()=>No(s,n.peek())==="right",u=()=>f()?O.slideInRight:O.slideInLeft,C=()=>f()?O.slideOutRight:O.slideOutLeft,h=S=>{S.key==="Escape"&&g("esc")},D=!1,B=null;Or(()=>{t()&&o()==="modal"?(D=!1,B=document.activeElement,document.addEventListener("keydown",h,!0),d||(d=et()),queueMicrotask(()=>{t.peek()&&!l&&(l=ut(s,{restore:B}))})):(document.removeEventListener("keydown",h,!0),l?.(),l=null,B=null,d?.(),d=null)}),zu(()=>{document.removeEventListener("keydown",h,!0),l?.(),d?.(),m?.destroy(),V?.()}),Or(()=>{!t()&&c?.isConnected&&!D&&ie(c,C(),{duration:"short4",easing:"emphasizedAccelerate"})});let L=S=>{c=S,pt(ie(S,u(),{duration:"medium2",easing:"emphasizedDecelerate"})),m?.destroy(),m=At(S,{axis:"x",threshold:8,filter(y){return!(!a()||i()||o()!=="modal")},onStart(){S.getAnimations?.()?.forEach(y=>y.cancel()),S.style.transition="none"},onMove({dx:y}){let P=f(),q=y;P?y<0&&(q=Ge(y,.2)):y>0&&(q=Ge(y,.2)),S.style.transform=`translateX(${q}px)`;let w=S.offsetWidth||300,N=Math.min(1,Math.max(0,Math.abs(q)/w));p&&(p.style.opacity=String(1-N*.7))},onEnd({dx:y,vx:P,cancelled:q}){let w=f(),N=S.offsetWidth||300,_=w?P>.4||y>N*.35:P<-.4||y<-N*.35;if(!q&&_){D=!0;let j=w?"translateX(100%)":"translateX(-100%)",K=Math.max(0,N-Math.abs(y)),J=Math.min(300,Math.max(120,Math.round(K/Math.max(Math.abs(P),.8))));p&&ie(p,O.fadeOut,{duration:J,easing:"emphasizedAccelerate"}),ie(S,[{transform:S.style.transform||`translateX(${y}px)`},{transform:j}],{duration:J,easing:"emphasizedAccelerate",fill:"forwards"}),g("swipe")}else{if(p){let K=ie(p,[{opacity:p.style.opacity||"0.5"},{opacity:1}],{duration:"short4",easing:"emphasizedDecelerate"});K.finished.then(()=>{try{K.cancel()}catch{}p&&(p.style.opacity="")})}let j=ie(S,[{transform:S.style.transform||`translateX(${y}px)`},{transform:"translateX(0)"}],{duration:"short4",easing:"emphasizedDecelerate"});j.finished.then(()=>{try{j.cancel()}catch{}S&&(S.style.transform="")})}}})},V=null,$=S=>{V?.(),V=Ze(S,s),queueMicrotask(()=>{try{S.isConnected&&S.showPopover?.()}catch{}})},A=S=>{let y=S.querySelector("slot"),P=()=>S.classList.toggle("has",y.assignedElements().length>0);y.addEventListener("slotchange",P),P()};return gi`
      ${()=>o()==="standard"?gi`<aside class=${()=>`std ${n()}${t()?" open":""}`} ?inert=${()=>!t()} part="surface"
                        aria-label=${()=>r()||"Navigation"}>
              <div class="inner">
                <div class="content" part="content"><slot></slot></div>
                <div class="footer" part="footer" ref=${A}><slot name="footer"></slot></div>
              </div>
            </aside>`:null}
      ${ee(()=>t()&&o()==="modal",()=>gi`
      <div class="overlay" popover="manual" ref=${$}>
        <div class="scrim" part="scrim" aria-hidden="true"
             ref=${S=>{p=S}}
             @click=${()=>g("scrim")}></div>
        <div class=${()=>`surface ${n()} ${f()?"right":"left"}`} part="surface" role="dialog" aria-modal="true"
               aria-label=${()=>r()||"Navigation"} tabindex="-1" ref=${L}>
          <div class="content" part="content"><slot></slot></div>
          <div class="footer" part="footer" ref=${A}><slot name="footer"></slot></div>
        </div>
      </div>`,{enter:O.fadeIn,exit:O.fadeOut,exitDuration:"short4",onEntered:()=>s.emit("opened"),onExited:()=>{m?.destroy(),V?.(),V=null,s.emit("closed")}})}`}});import{define as Mu,html as Cu,css as Lu,vars as Vu,signal as Eu,effect as Au,computed as Fu}from"../core/alacris.js";var Ht=Vu("ui-app-bar",{bg:e.color.surface,scrolledBg:e.color.surfaceContainer,fg:e.color.onSurface,heightSmall:"64px",heightMedium:"112px",heightLarge:"152px",font:e.type.titleLg,tracking:e.tracking.titleLg}),Du=Lu`
  :host {
    display: block;
    position: sticky;
    inset-block-start: 0;
    z-index: ${e.z.appBar};
  }
  .bar {
    display: grid;
    grid-template-columns: auto 1fr auto;
    align-items: center;
    column-gap: ${e.space(1)};
    padding-inline: ${e.space(1)};
    block-size: ${Ht.heightSmall};
    background: ${Ht.bg};
    color: ${Ht.fg};
    box-shadow: none;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                box-shadow ${e.duration.short4} ${e.easing.standard};
  }
  .raised { background: ${Ht.scrolledBg}; box-shadow: ${e.elevation[2]}; }
  .title {
    font: ${Ht.font};
    letter-spacing: ${Ht.tracking};
    padding-inline: ${e.space(1)};
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .center .title { text-align: center; }
  .nav, .actions { display: inline-flex; align-items: center; gap: ${e.space(1)}; }
  .medium, .large {
    grid-template-rows: ${Ht.heightSmall} 1fr;
    grid-template-areas: 'nav . actions' 'title title title';
    align-items: start;
  }
  .medium { block-size: ${Ht.heightMedium}; }
  .large { block-size: ${Ht.heightLarge}; }
  .medium .nav, .large .nav { grid-area: nav; align-self: center; }
  .medium .actions, .large .actions { grid-area: actions; align-self: center; }
  .medium .title, .large .title {
    grid-area: title;
    align-self: end;
    padding-block-end: ${e.space(4)};
    padding-inline: ${e.space(3)};
  }
  .medium .title { font: ${e.type.headlineSm}; letter-spacing: ${e.tracking.headlineSm}; }
  .large .title { font: ${e.type.headlineMd}; letter-spacing: ${e.tracking.headlineMd}; }
`;Mu("ui-app-bar",{props:{variant:"small",elevated:!1,scrollElevate:!1},styles:[z,Du],setup({variant:t,elevated:o,scrollElevate:n},i){let a=Eu(!1);Au(()=>{if(!n()){a.set(!1);return}let s=()=>a.set((window.scrollY||0)>0);return s(),window.addEventListener("scroll",s,{passive:!0}),()=>window.removeEventListener("scroll",s)});let r=Fu(()=>`bar ${t()}${o()||a()?" raised":""}`);return Cu`
      <header class=${r} part="bar">
        <div class="nav"><slot name="navigation"></slot></div>
        <div class="title"><slot></slot></div>
        <div class="actions"><slot name="actions"></slot></div>
      </header>`}});import{define as Hu,html as Bu,css as Pu,vars as Ru,computed as Tu}from"../core/alacris.js";var gn=Ru("ui-bottom-app-bar",{height:"80px",bg:e.color.surfaceContainer,fg:e.color.onSurface,shadow:e.elevation[2]}),Iu=Pu`
  :host { display: block; }
  .bar {
    position: relative;
    display: flex;
    align-items: center;
    block-size: ${gn.height};
    padding-inline: ${e.space(1)} ${e.space(4)};
    background: ${gn.bg};
    color: ${gn.fg};
    box-shadow: ${gn.shadow};
  }
  .nav, .actions, .fab {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(1)};
  }
  .nav { order: 0; }
  .actions { order: 1; margin-inline-start: auto; }
  .fab { order: 2; margin-inline-start: ${e.space(2)}; }
  .start .fab { order: 1; }
  .start .actions { order: 2; }
  .center .fab {
    order: 0;
    position: absolute;
    inset-inline-start: 50%;
    translate: -50% 0;
    margin: 0;
  }
`;Hu("ui-bottom-app-bar",{props:{label:"Bottom app bar",fabAlign:"end"},styles:[z,Iu],setup({label:t,fabAlign:o}){let n=Tu(()=>`bar ${o()==="center"?"center":o()==="start"?"start":"end"}`);return Bu`
      <div class=${n} part="bar" role="toolbar" aria-label=${()=>t()||"Bottom app bar"}>
        <div class="nav" part="navigation"><slot name="navigation"></slot></div>
        <div class="fab" part="fab"><slot name="fab"></slot></div>
        <div class="actions" part="actions"><slot name="actions"></slot></div>
      </div>`}});import{define as Ou,html as qu,css as Nu,vars as Wu}from"../core/alacris.js";var vo=Wu("ui-toolbar",{height:"64px",bg:e.color.surfaceContainer,fg:e.color.onSurface,radius:e.radius.full,pad:e.space(2),elevation:e.elevation[2]}),ju=Nu`
  :host { display: inline-flex; vertical-align: middle; }
  .bar {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(1)};
    min-block-size: ${vo.height};
    padding: ${vo.pad};
    background: ${vo.bg};
    color: ${vo.fg};
    border-radius: ${vo.radius};
    box-shadow: ${vo.elevation};
  }
  .actions {
    display: inline-flex;
    align-items: center;
    gap: ${e.space(1)};
    padding-inline: ${e.space(1)};
  }
  .fab { display: inline-flex; align-items: center; }
`;Ou("ui-toolbar",{props:{label:""},styles:[z,ju],setup({label:t}){return qu`
      <div class="bar" part="bar" role="toolbar" aria-label=${()=>t()||null}>
        <div class="actions" part="actions"><slot></slot></div>
        <div class="fab" part="fab"><slot name="fab"></slot></div>
      </div>`}});import{define as Ju,html as Qu,css as Zu,vars as ef,onCleanup as tf}from"../core/alacris.js";import{define as _u,html as Uu,css as Ku,vars as Xu,effect as Yu}from"../core/alacris.js";var Mt=Xu("ui-accordion-item",{headerMinHeight:"48px",padInline:e.space(4),headerFg:e.color.onSurface,iconFg:e.color.onSurfaceVariant,contentFg:e.color.onSurfaceVariant,font:e.type.titleMd,tracking:e.tracking.titleMd,contentFont:e.type.bodyMd,contentTracking:e.tracking.bodyMd}),Gu=Ku`
  :host { display: block; }
  .heading { margin: 0; font: inherit; }
  .header {
    position: relative;
    isolation: isolate;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: ${e.space(3)};
    inline-size: 100%;
    min-block-size: calc(${Mt.headerMinHeight} + var(--ui-density, 0) * 4px);
    padding-inline: ${Mt.padInline};
    padding-block: ${e.space(2)};
    border: none;
    background: transparent;
    color: ${Mt.headerFg};
    font: ${Mt.font};
    letter-spacing: ${Mt.tracking};
    text-align: start;
    cursor: pointer;
    user-select: none;
  }
  ${X(".header")}
  .layer {
    position: absolute; inset: 0; z-index: -1;
    background: currentColor; opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .header:hover .layer { opacity: ${e.state.hover}; }
  .header:focus-visible .layer { opacity: ${e.state.focus}; }
  .header:active .layer { opacity: ${e.state.pressed}; }
  .header:disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .chevron {
    color: ${Mt.iconFg};
    transition: rotate ${e.duration.short4} ${e.easing.standard};
  }
  .header:disabled .chevron { color: inherit; }
  .chevron.open { rotate: 180deg; }
  .content { overflow: hidden; }
  .content[hidden] { display: none; }
  .body {
    padding-inline: ${Mt.padInline};
    padding-block-end: ${e.space(4)};
    font: ${Mt.contentFont};
    letter-spacing: ${Mt.contentTracking};
    color: ${Mt.contentFg};
  }
`;_u("ui-accordion-item",{props:{value:"",expanded:!1,disabled:!1,headline:""},styles:[z,Gu],setup({value:t,expanded:o,disabled:n,headline:i},a){let r=null,s=null,l=c=>{let p=r;if(s?.cancel(),s=null,c){p.hidden=!1;let m=p.scrollHeight;if(!m)return;let g=s=ie(p,[{blockSize:"0px"},{blockSize:`${m}px`}],{duration:"medium2",easing:"emphasizedDecelerate"});g.finished.then(()=>{s===g&&(s=null,g.cancel())},()=>{})}else{let m=p.scrollHeight;if(!m){p.hidden=!0;return}let g=s=ie(p,[{blockSize:`${m}px`},{blockSize:"0px"}],{duration:"short4",easing:"emphasizedAccelerate"});g.finished.then(()=>{s===g&&(s=null,g.cancel(),p.hidden=!0)},()=>{})}};return Yu(()=>{let c=o();r&&l(c)}),Uu`
      <h3 class="heading">
        <button part="header" class="header" type="button" id="header"
                ?disabled=${n}
                aria-expanded=${()=>String(o())}
                aria-controls="content"
                @click=${()=>{n()||(o.set(!o()),a.emit("ui-accordion-toggle",{value:t(),expanded:o()}))}}
                ref=${c=>G(c,{disabled:n})}>
          <span class="layer" aria-hidden="true"></span>
          <span class="headline">${i}</span>
          <ui-icon class=${()=>`chevron${o()?" open":""}`} name="expand-more"></ui-icon>
        </button>
      </h3>
      <div part="content" class="content" id="content" role="region" aria-labelledby="header" ?inert=${()=>!o()}
           ref=${c=>{r=c,c.hidden=!o.peek()}}>
        <div class="body" part="body"><slot></slot></div>
      </div>`}});var of=ef("ui-accordion",{dividerColor:e.color.outlineVariant}),nf=Zu`
  :host { display: block; }
  ::slotted(ui-accordion-item:not(:first-child)) {
    border-block-start: 1px solid ${of.dividerColor};
  }
`;Ju("ui-accordion",{props:{multi:!1},styles:[z,nf],setup({multi:t},o){let n=i=>{let a=i.target;if(!t()&&i.detail?.expanded)for(let r of o.querySelectorAll("ui-accordion-item"))r!==a&&r.expanded&&(r.expanded=!1);o.emit("change",{value:i.detail?.value})};return o.addEventListener("ui-accordion-toggle",n),tf(()=>o.removeEventListener("ui-accordion-toggle",n)),Qu`<slot></slot>`}});import{define as rf,html as af,css as sf,vars as lf,effect as cf}from"../core/alacris.js";var Ut=lf("ui-breadcrumbs",{fg:e.color.onSurfaceVariant,currentFg:e.color.onSurface,separatorFg:e.color.onSurfaceVariant,gap:e.space(2),font:e.type.bodyMd,tracking:e.tracking.bodyMd}),df=sf`
  :host { display: block; }
  nav {
    font: ${Ut.font};
    letter-spacing: ${Ut.tracking};
    color: ${Ut.fg};
  }
  .list {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: ${Ut.gap};
  }
  ::slotted(*) { display: inline-flex; align-items: center; color: inherit; }
  ::slotted(a) { color: inherit; text-decoration: none; }
  ::slotted(a:hover) { color: ${Ut.currentFg}; text-decoration: underline; }
  ::slotted([aria-current="page"]) { color: ${Ut.currentFg}; }
  ::slotted(*:not(:first-child))::before {
    content: var(--_ui-breadcrumbs-sep, "/");
    display: inline-block;
    flex: none;
    margin-inline-end: ${Ut.gap};
    color: ${Ut.separatorFg};
    inline-size: var(--_ui-breadcrumbs-sep-size, auto);
    block-size: var(--_ui-breadcrumbs-sep-size, auto);
    background: var(--_ui-breadcrumbs-sep-bg, none);
    -webkit-mask: var(--_ui-breadcrumbs-sep-mask, none) center / contain no-repeat;
    mask: var(--_ui-breadcrumbs-sep-mask, none) center / contain no-repeat;
  }
`;rf("ui-breadcrumbs",{props:{separator:"/",separatorIcon:"",label:"Breadcrumb"},styles:[z,df],setup({separator:t,separatorIcon:o,label:n},i){return cf(()=>{zo();let a=o()&&So(o()),r=i.style;if(a){let s=`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="${a}"/></svg>`;r.setProperty("--_ui-breadcrumbs-sep",'""'),r.setProperty("--_ui-breadcrumbs-sep-mask",`url("data:image/svg+xml,${encodeURIComponent(s)}")`),r.setProperty("--_ui-breadcrumbs-sep-bg","currentColor"),r.setProperty("--_ui-breadcrumbs-sep-size","1em")}else r.setProperty("--_ui-breadcrumbs-sep",JSON.stringify(t())),r.removeProperty("--_ui-breadcrumbs-sep-mask"),r.removeProperty("--_ui-breadcrumbs-sep-bg"),r.removeProperty("--_ui-breadcrumbs-sep-size")}),af`
      <nav part="nav" aria-label=${n}>
        <div class="list" part="list"><slot></slot></div>
      </nav>`}});import{define as gf,html as bf,css as hf,vars as $f,effect as vf}from"../core/alacris.js";import{define as pf,html as bn,css as uf,vars as ff}from"../core/alacris.js";var nt=ff("ui-step",{indicatorSize:"24px",bg:e.color.surfaceContainerHighest,fg:e.color.onSurfaceVariant,activeBg:e.color.primary,activeFg:e.color.onPrimary,labelFg:e.color.onSurfaceVariant,labelFgActive:e.color.onSurface,font:e.type.titleSm,tracking:e.tracking.titleSm,optionalFont:e.type.bodySm,optionalTracking:e.tracking.bodySm}),mf=uf`
  :host {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: ${e.space(2)};
    padding-inline: ${e.space(2)};
    text-align: center;
  }
  .indicator {
    display: grid;
    place-items: center;
    inline-size: ${nt.indicatorSize};
    block-size: ${nt.indicatorSize};
    border-radius: ${e.radius.full};
    background: ${nt.bg};
    color: ${nt.fg};
    font: ${e.type.labelMd};
    letter-spacing: ${e.tracking.labelMd};
    --ui-icon-size: 16px;
    transition: background-color ${e.duration.short4} ${e.easing.standard},
                color ${e.duration.short4} ${e.easing.standard};
  }
  .indicator.active, .indicator.completed {
    background: ${nt.activeBg};
    color: ${nt.activeFg};
  }
  .label {
    font: ${nt.font};
    letter-spacing: ${nt.tracking};
    color: ${nt.labelFg};
    transition: color ${e.duration.short4} ${e.easing.standard};
  }
  .label.active { color: ${nt.labelFgActive}; }
  .optional {
    font: ${nt.optionalFont};
    letter-spacing: ${nt.optionalTracking};
    color: ${nt.labelFg};
  }
`;pf("ui-step",{props:{label:"",index:0,state:"upcoming",optionalText:""},styles:[z,mf],setup({label:t,index:o,state:n,optionalText:i}){return bn`
      <span part="indicator" class=${()=>`indicator ${n()}`} aria-hidden="true">
        ${()=>n()==="completed"?bn`<ui-icon name="check"></ui-icon>`:bn`${()=>o()+1}`}
      </span>
      <span part="label" class=${()=>`label ${n()}`}>${t}</span>
      ${()=>i()?bn`<span class="optional">${i}</span>`:null}`}});var qr=$f("ui-stepper",{connector:e.color.outlineVariant,connectorActive:e.color.primary}),yf=hf`
  :host { display: block; }
  .row {
    display: flex;
    align-items: flex-start;
  }
  ::slotted(ui-step) {
    flex: 1;
    min-inline-size: 0;
    position: relative;
  }
  ::slotted(ui-step:not(:first-child))::before {
    content: "";
    position: absolute;
    inset-block-start: 12px;
    inset-inline-start: calc(-50% + 20px);
    inset-inline-end: calc(50% + 20px);
    block-size: 1px;
    background: ${qr.connector};
    transition: background-color ${e.duration.short4} ${e.easing.standard};
  }
  ::slotted(ui-step[data-state="completed"]:not(:first-child))::before,
  ::slotted(ui-step[data-state="active"]:not(:first-child))::before {
    background: ${qr.connectorActive};
  }
`;gf("ui-stepper",{props:{active:0},styles:[z,yf],setup({active:t},o){let n=()=>{let i=t(),a=o.querySelectorAll("ui-step"),r=0;for(let s of a){let l=r<i?"completed":r===i?"active":"upcoming";s.index=r,s.state=l,s.setAttribute("data-state",l),s.setAttribute("role","listitem"),l==="active"?s.setAttribute("aria-current","step"):s.removeAttribute("aria-current"),r++}};return vf(n),bf`<div class="row" part="row" role="list"><slot @slotchange=${n}></slot></div>`}});import{define as Cf,html as Lf,css as Vf,vars as Ef,effect as Af,onCleanup as Nr}from"../core/alacris.js";import{define as xf,html as hn,css as kf,vars as wf,computed as zf,onCleanup as Sf}from"../core/alacris.js";var io=wf("ui-nav-item",{pillBg:e.color.secondaryContainer,iconFg:e.color.onSurfaceVariant,iconFgActive:e.color.onSecondaryContainer,labelFg:e.color.onSurfaceVariant,labelFgActive:e.color.onSurface,font:e.type.labelMd,tracking:e.tracking.labelMd}),Mf=kf`
  :host { display: block; }
  :host(:focus-visible) {
    outline: ${e.focus.ring};
    outline-offset: calc(-1 * ${e.focus.ringWidth});
    border-radius: ${e.radius.sm};
  }
  .control {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: ${e.space(1)};
    inline-size: 100%;
    block-size: 100%;
    min-inline-size: 48px;
    padding-block: ${e.space(3)};
    border: none;
    background: transparent;
    cursor: pointer;
    user-select: none;
    outline: none;
    color: ${io.iconFg};
  }
  .pill {
    position: relative;
    isolation: isolate;
    display: grid;
    place-items: center;
    inline-size: 56px;
    block-size: 32px;
    border-radius: ${e.radius.full};
    transition: color ${e.duration.short4} ${e.easing.standard};
  }
  .bg {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: ${io.pillBg};
    opacity: 0;
    scale: 0.6 1;
    transition: opacity ${e.duration.short4} ${e.easing.standard},
                scale ${e.duration.medium2} ${e.easing.emphasizedDecelerate};
  }
  .layer {
    position: absolute; inset: 0; z-index: -1;
    border-radius: inherit;
    background: currentColor;
    opacity: 0;
    transition: opacity ${e.duration.short2} ${e.easing.standard};
  }
  .control:hover .layer { opacity: ${e.state.hover}; }
  .control:focus-visible .layer, :host(:focus-visible) .layer { opacity: ${e.state.focus}; }
  .control:active .layer { opacity: ${e.state.pressed}; }
  .selected .pill { color: ${io.iconFgActive}; }
  .selected .bg { opacity: 1; scale: 1; }
  .label {
    font: ${io.font};
    letter-spacing: ${io.tracking};
    color: ${io.labelFg};
    white-space: nowrap;
    transition: color ${e.duration.short4} ${e.easing.standard};
  }
  .selected .label { color: ${io.labelFgActive}; }
  .control:disabled {
    cursor: default;
    pointer-events: none;
    color: color-mix(in srgb, ${e.color.onSurface} calc(${e.state.disabledContent} * 100%), transparent);
  }
  .control:disabled .label { color: inherit; }
`;xf("ui-nav-item",{props:{value:"",icon:"",activeIcon:"",label:"",selected:!1,disabled:!1},styles:[z,Mf],setup({value:t,icon:o,activeIcon:n,label:i,selected:a,disabled:r},s){let l=null,d=()=>l?.focus();s.addEventListener("focus",d);let c=g=>{g.key!=="Enter"&&g.key!==" "||g.defaultPrevented||!l||s.shadowRoot?.activeElement!==l&&(g.preventDefault(),l.click())};s.addEventListener("keydown",c),Sf(()=>{s.removeEventListener("focus",d),s.removeEventListener("keydown",c)});let p=zf(()=>a()&&n()||o());return hn`
      <button part="control" class=${()=>`control${a()?" selected":""}`}
              type="button" tabindex="-1" ?disabled=${r}
              aria-label=${()=>i()||t()}
              aria-current=${()=>a()?"page":null}
              @click=${()=>{r()||s.emit("ui-nav-select",{value:t()})}}
              ref=${g=>l=g}>
        <span part="pill" class="pill" ref=${g=>G(g,{disabled:r,centered:!0})}>
          <span class="bg" aria-hidden="true"></span>
          <span class="layer" aria-hidden="true"></span>
          ${()=>p()?hn`<ui-icon name=${p}></ui-icon>`:hn`<slot name="icon"></slot>`}
        </span>
        ${()=>i()?hn`<span class="label">${i}</span>`:null}
      </button>`}});var bi=Ef("ui-bottom-nav",{height:"80px",bg:e.color.surfaceContainer,shadow:"none"}),Ff=Vf`
  :host { display: block; }
  .bar {
    display: flex;
    align-items: stretch;
    justify-content: space-around;
    block-size: ${bi.height};
    background: ${bi.bg};
    box-shadow: ${bi.shadow};
  }
  ::slotted(ui-nav-item) { flex: 1; max-inline-size: 168px; }
`;Cf("ui-bottom-nav",{props:{value:"",label:""},styles:[z,Ff],setup({value:t,label:o},n){let i=Oe(n,{selector:"ui-nav-item",orientation:"horizontal",skip:s=>s.disabled});Nr(()=>i.destroy());let a=()=>{for(let s of n.querySelectorAll("ui-nav-item"))s.selected=s.value===t();i.refresh()};Af(a);let r=s=>{let l=s.detail?.value;l===void 0||l===t()||(t.set(l),n.emit("change",{value:l}))};return n.addEventListener("ui-nav-select",r),Nr(()=>n.removeEventListener("ui-nav-select",r)),Lf`
      <nav class="bar" part="bar" aria-label=${()=>o()||null}>
        <slot @slotchange=${a}></slot>
      </nav>`}});import{define as Df,html as Hf,css as Bf,vars as Pf,effect as Rf,onCleanup as Wr}from"../core/alacris.js";var $n=Pf("ui-nav-rail",{width:"80px",bg:e.color.surface,pad:e.space(3)}),Tf=Bf`
  :host { display: block; inline-size: ${$n.width}; block-size: 100%; }
  .rail {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: ${e.space(3)};
    box-sizing: border-box;
    inline-size: ${$n.width};
    min-block-size: 100%;
    padding-block: ${$n.pad};
    background: ${$n.bg};
  }
  .lead, .fab { display: flex; flex-direction: column; align-items: center; gap: ${e.space(2)}; }
  .lead:not(.has), .fab:not(.has) { display: none; }
  .destinations {
    display: flex;
    flex-direction: column;
    align-items: stretch;
    gap: ${e.space(1)};
    inline-size: 100%;
    flex: 1;
  }
  .destinations.start { justify-content: flex-start; }
  .destinations.center { justify-content: center; }
  .destinations.end { justify-content: flex-end; }
  ::slotted(ui-nav-item) { inline-size: 100%; }
`;Df("ui-nav-rail",{props:{value:"",label:"",align:"start"},styles:[z,Tf],setup({value:t,label:o,align:n},i){let a=Oe(i,{selector:"ui-nav-item",orientation:"vertical",skip:d=>d.disabled});Wr(()=>a.destroy());let r=()=>{for(let d of i.querySelectorAll("ui-nav-item"))d.selected=d.value===t();a.refresh()};Rf(r);let s=d=>{let c=d.detail?.value;c===void 0||c===t()||(t.set(c),i.emit("change",{value:c}))};i.addEventListener("ui-nav-select",s),Wr(()=>i.removeEventListener("ui-nav-select",s));let l=(d,c)=>d.addEventListener("slotchange",()=>c(d.assignedElements().length>0));return Hf`
      <nav class="rail" part="rail" aria-label=${()=>o()||null}>
        <div class="lead" ref=${d=>l(d.querySelector("slot"),c=>d.classList.toggle("has",c))}>
          <slot name="menu"></slot>
        </div>
        <div class="fab" ref=${d=>l(d.querySelector("slot"),c=>d.classList.toggle("has",c))}>
          <slot name="fab"></slot>
        </div>
        <div class=${()=>`destinations ${n()||"start"}`}>
          <slot @slotchange=${r}></slot>
        </div>
      </nav>`}});import{define as If,html as Of,css as qf,effect as qo}from"../core/alacris.js";If("ui-stack",{props:{direction:"column",gap:"2",align:"",justify:"",wrap:!1},styles:[z,qf`:host { display: flex; }`],setup({direction:t,gap:o,align:n,justify:i,wrap:a},r){return qo(()=>{r.style.flexDirection=t()}),qo(()=>{let s=String(o()??"").trim();r.style.gap=/^\d+$/.test(s)?e.space(s):s}),qo(()=>{r.style.alignItems=n()||""}),qo(()=>{r.style.justifyContent=i()||""}),qo(()=>{r.style.flexWrap=a()?"wrap":""}),Of`<slot></slot>`}});import{define as Nf,html as Wf,css as jf,vars as _f,effect as jr}from"../core/alacris.js";var ro=_f("ui-container",{sm:"640px",md:"960px",lg:"1280px",xl:"1536px",gutter:e.space(6),gutterNarrow:e.space(4)}),Uf=jf`
  :host {
    display: block;
    inline-size: 100%;
    margin-inline: auto;
    max-inline-size: var(--_ui-container-max, none);
    padding-inline: var(--_ui-container-pad, 0);
  }
  @media (max-width: 600px) {
    :host { padding-inline: var(--_ui-container-pad-narrow, 0); }
  }
`;Nf("ui-container",{props:{size:"md",gutters:!0},styles:[z,Uf],setup({size:t,gutters:o},n){let i={sm:ro.sm,md:ro.md,lg:ro.lg,xl:ro.xl,full:"none"};return jr(()=>{n.style.setProperty("--_ui-container-max",i[t()]||ro.md)}),jr(()=>{o()?(n.style.setProperty("--_ui-container-pad",ro.gutter),n.style.setProperty("--_ui-container-pad-narrow",ro.gutterNarrow)):(n.style.removeProperty("--_ui-container-pad"),n.style.removeProperty("--_ui-container-pad-narrow"))}),Wf`<slot></slot>`}});import{define as Kf,html as Xf,css as Yf,effect as vn}from"../core/alacris.js";var Gf=t=>t.replace(/-([a-z0-9])/g,(o,n)=>n.toUpperCase());Kf("ui-surface",{props:{elevation:0,radius:"md",bg:"surface",outlined:!1},styles:[z,Yf`
    :host {
      display: block;
      transition: box-shadow ${e.duration.short4} ${e.easing.standard};
    }
  `],setup({elevation:t,radius:o,bg:n,outlined:i},a){return vn(()=>{let r=Gf(n());a.style.background=e.color[r]||e.color.surface;let s=e.color["on"+r[0].toUpperCase()+r.slice(1)];a.style.color=s||e.color.onSurface}),vn(()=>{let r=Math.max(0,Math.min(5,Math.round(Number(t())||0)));a.style.boxShadow=e.elevation[r]}),vn(()=>{a.style.borderRadius=e.radius[o()]||e.radius.md}),vn(()=>{a.style.border=i()?`1px solid ${e.color.outlineVariant}`:""}),Xf`<slot></slot>`}});export{Ur as DEFAULT_FONT_PRESET,_r as FONT_PRESETS,Kr as FONT_STACKS,Xr as TYPE_ROLES,Zr as activeTheme,Vn as aggregateRow,ie as animate,ea as applyTheme,Re as autoUpdate,z as base,da as calculateVelocity,At as createSwipeTracker,Jr as createTheme,Fn as downloadText,sa as duration,la as easing,Hi as filterRows,Ze as fitToViewport,X as focusRingOn,ut as focusTrap,Sn as focusables,ze as formBind,O as fx,Yr as googleFontsHref,Ti as groupRows,$a as iconNames,So as iconPath,Fi as inferColumns,ta as loadThemeFonts,Pi as paginate,Mi as position,xn as prefersReducedMotion,ee as presence,Dn as processTable,Ei as registerIcons,pt as releaseFill,Gr as resolveTypography,G as ripple,Oe as rovingTabindex,Ge as rubberBand,na as scheme,oa as schemePreference,et as scrollLock,wa as scrollbarOn,ia as setScheme,ko as settled,Mp as showSnackbar,Bi as sortRows,Hn as stateLayerOn,e as sys,Qr as themeCss,An as toCsv,ra as toggleScheme,zi as trackViewport,aa as typeRule,jo as viewportInsets,kn as visibleBounds,Di as visibleColumns,ca as withFlip};
