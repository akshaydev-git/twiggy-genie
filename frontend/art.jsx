import React from "react"
export function Genie({mini=false}){
 return <svg aria-hidden="true" viewBox={mini?"49 17 115 104":"0 0 220 161"} fill="none" strokeLinecap="round" strokeLinejoin="round">
 {!mini&&<><ellipse cx="110" cy="147" rx="57" ry="6" fill="#f4ded0"/>
 <path d="M37 60q-1 15-15 16 14 1 15 16 2-15 15-16-13-1-15-16M174 16q-2 14-13 15 11 1 13 15 2-14 13-15-11-1-13-15" fill="#ffb632" stroke="#46211b" strokeWidth="2"/>
 <path d="M57 40l-6-9m14 4-2-10m-16 23-10-4M180 87l8-3m-5 12 10 1" stroke="#fa6039" strokeWidth="4"/></>}
 <path d="M76 105C52 83 62 54 85 49c19-4 24-14 19-26 30 2 29 25 42 36 19 21 5 44-12 50z" fill="#ff633b" stroke="#42221e" strokeWidth="3.6"/>
 <path d="M78 69c-6 8-6 15-3 21m11-28 6-2" stroke="#ffaf78" strokeWidth="5"/>
 <g fill="#351e1d"><ellipse cx="97" cy="78" rx="4" ry="6"/><ellipse cx="129" cy="78" rx="4" ry="6"/></g>
 <path d="M107 85q6 9 12 0" stroke="#351e1d" strokeWidth="3.6"/>
 <path d="M86 87h6m43 0h6" stroke="#ffb78a" strokeWidth="5"/>
 {!mini&&<><path d="M141 109l43-53m-35 56 49-38" stroke="#42221e" strokeWidth="5"/>
 <path d="M55 107q8 27 39 34v5h32v-5q30-7 39-34z" fill="#fffaf0" stroke="#42221e" strokeWidth="3.5"/>
 <path d="M66 119q44 7 88 0" stroke="#ff643d" strokeWidth="5"/>
 <rect x="50" y="101" width="120" height="10" rx="5" fill="#fffdf7" stroke="#42221e" strokeWidth="3.5"/>
 <path d="M81 106c-11-2-7-16 3-13 10 4 9 16-3 13ZM138 106c11-2 7-16-3-13-10 4-9 16 3 13Z" fill="#ff8052" stroke="#42221e" strokeWidth="3"/></>}
 </svg>
}
export function Bag(){
 return <svg viewBox="0 0 160 134" width="140" aria-hidden="true" fill="none" strokeLinecap="round" strokeLinejoin="round">
 <ellipse cx="78" cy="119" rx="48" ry="5" fill="#f1e8df"/>
 <g transform="rotate(-8 80 72)" stroke="#8c5236" strokeWidth="2.6">
 <path d="M57 57q-1-46 20-46t21 46" />
 <path d="M41 43h77l-6 72H35Z" fill="#ffdaab"/>
 <path d="M41 43l10 6h56l11-6M107 50l-6 65h11l6-72" fill="#ecaa71"/>
 <path d="M60 60c0-48 33-48 33 0" />
 <path d="M65 78v4m21-4v4m-15 7q5 4 10 0" strokeWidth="3"/>
 </g><path d="M24 38v13m-6-7h12m99 28v10m-5-5h10M116 16l-5 8m12 1-7 5" stroke="#ff8d52" strokeWidth="3"/></svg>
}
