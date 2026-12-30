// Each path is drawn on a 24-unit grid. Icon names and geometry never come from account data.
const head = 'M16 7.3a4 4 0 1 1-8 0 4 4 0 1 1 8 0Z'
const shoulders = 'M4.3 19.4c.3-3.3 3.2-5.4 7.7-5.4s7.4 2.1 7.7 5.4c.06.86-.54 1.4-1.4 1.4H5.7c-.86 0-1.46-.54-1.4-1.4Z'
const circle = 'M21.5 12a9.5 9.5 0 1 1-19 0 9.5 9.5 0 1 1 19 0Z'
const paths = {
person:head+' '+shoulders,
admin:'M12 2.2 20 5v6.3c0 5.1-3.3 8.3-8 10.5-4.7-2.2-8-5.4-8-10.5V5z M14.3 9.3a2.3 2.3 0 1 1-4.6 0 2.3 2.3 0 1 1 4.6 0Z M8.1 15.3c1.3-2.6 6.5-2.6 7.8 0',
personOk:'M13 7a3.8 3.8 0 1 1-7.6 0 3.8 3.8 0 1 1 7.6 0Z M2.5 20c0-4.5 3.1-6.2 6.7-6.2 1.8 0 3.2.3 4.3 1 M15.8 9l2.2 2.2 4.2-4.6',
personEdit:'M14 7a3.8 3.8 0 1 1-7.6 0 3.8 3.8 0 1 1 7.6 0Z M3 20.5C3 16 6.1 14 10.2 14h1.4 M13 21l.7-3.3 6-6a1.3 1.3 0 0 1 1.8 0l.7.7a1.3 1.3 0 0 1 0 1.8l-6 6z',
lock:'M6 10h12a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2Z M7.5 10V7a4.5 4.5 0 0 1 9 0v3 M12 14v3',
pause:circle+' M9.5 8.6v6.8 M14.5 8.6v6.8',
ban:circle+' M5.4 5.4l13.2 13.2',
gauge:'M4.8 19a9.7 9.7 0 1 1 14.4 0H4.8Z M12 14l4.2-5 M6.5 13h.4 M12 7v.6 M17.2 13h.4',
expired:'M12.5 21.4A9.5 9.5 0 1 1 21.4 12 M12 6.5V12l2 1.1 M16 16l5.2 5.2 M21.2 16 16 21.2',
warning:'M10.2 4.8a2 2 0 0 1 3.6 0l8 13.7a1.8 1.8 0 0 1-1.6 2.5H3.8a1.8 1.8 0 0 1-1.6-2.5Z M12 9v4.6 M12 17v.1',
offline:'M2.6 8a15.6 15.6 0 0 1 2.9-1.6 M9.6 5.2A15.6 15.6 0 0 1 21.4 8 M5 12a11 11 0 0 1 4.4-2.3 M14 9.5a11 11 0 0 1 5 2.5 M8.3 16a5.8 5.8 0 0 1 6.9-.4 M12 19.5h.1 M3 3l18 18',
trash:'M3 6h18 M9 6V3h6v3 M5.4 6l.9 13.2A2 2 0 0 0 8.3 21h7.4a2 2 0 0 0 2-1.8L18.6 6 M10 10v7 M14 10v7',
infinity:'M12 12c-2.1-2.7-3.6-5-6-5a5 5 0 0 0 0 10c4.4 0 7.6-10 12-10a5 5 0 0 1 0 10c-2.4 0-3.9-2.3-6-5Z',
note:'M5 3h14a1.5 1.5 0 0 1 1.5 1.5V15L15 21H5a1.5 1.5 0 0 1-1.5-1.5v-15A1.5 1.5 0 0 1 5 3Z M14.5 21v-6.5h6 M8 8h8 M8 12h4',
loading:'M12 2.5a9.5 9.5 0 1 1-9.5 9.5',
scan:'M3 8V5q0-2 2-2h3 M16 3h3q2 0 2 2v3 M21 16v3q0 2-2 2h-3 M8 21H5q-2 0-2-2v-3 M7.5 12h9',
filter:'M3 5h18l-7 8v5l-4 2v-7Z',
chevron:'M6 9l6 6 6-6',
sun:'M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0 M12 1v2m0 18v2M1 12h2m18 0h2M4.2 4.2l1.5 1.5m12.6 12.6 1.5 1.5M4.2 19.8l1.5-1.5M18.3 5.7l1.5-1.5',
moon:'M21 13A9 9 0 1 1 11 3a7 7 0 0 0 10 10Z',
view:'M2 12Q12 -3 22 12Q12 27 2 12M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
hide:'M3 3l18 18M6 7Q4 8 2 12q5 8 13 6M10 5q7-1 12 7l-3 4M10 10a3 3 0 0 0 4 4',
up:'M12 20V4m-7 7 7-7 7 7',
ring:'M12 2a10 10 0 1 0 10 10H12ZM16 2.8a10 10 0 0 1 5.2 5.2H16Z',
trend:'M3 3v18h18M6 15l4-5 4 3 7-8',
bulk:'M5 3h11a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z M7 11l2 2 5-6 M8 21h11a2 2 0 0 0 2-2V8',
db:'M3 6C3 1 21 1 21 6S3 11 3 6v12c0 5 18 5 18 0V6M3 12c0 5 18 5 18 0',
personAdd:'M3 21v-2q0-5 5-5h4q5 0 5 5v2 M14 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0 M20 6v6m-3-3h6',
ok:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M8 12l3 3 5-6',
home:'M3 3h7v9H3z M14 3h7v5h-7z M3 16h7v5H3z M14 12h7v9h-7z',
users:'M15 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M12 7a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0 M16 4a3.5 3.5 0 0 1 0 7 M22 21v-2a4 4 0 0 0-4-4',
nodes:'M5 3H19Q21 3 21 5V8Q21 10 19 10H5Q3 10 3 8V5Q3 3 5 3 M5 14H19Q21 14 21 16V19Q21 21 19 21H5Q3 21 3 19V16Q3 14 5 14 M6.5 6.5h.2 M6.5 17.5h.2',
globe:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M2 12h20M12 2c6 6 6 14 0 20C6 16 6 8 12 2Z',
activity:'M2 12h4l4-9 4 18 4-9h4',stats:'M4 21V10 M10 21V4 M16 21v-8 M22 21V7',
shield:'M12 2l8 3v7q0 6-8 10-8-4-8-10V5z M9 12l2 2 4-5',
gear:'M9 3l.7-1h4.6L15 5l2 1 3-.6 2 4-2 2v2l2 2-2 4-3-.8-2 1L14 22h-4l-1-2.4-2-1-3 .8-2-4 2-2v-2l-2-2 2-4L7 6l2-1z M15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0',
copy:'M10 8h9q2 0 2 2v9q0 2-2 2h-9q-2 0-2-2v-9q0-2 2-2M16 5q0-2-2-2H5Q3 3 3 5v9q0 2 2 2',
link:'M10 13a5 5 0 0 0 7 .4l3-3a5 5 0 0 0-7-7l-1.5 1.4M14 11a5 5 0 0 0-7-.4l-3 3a5 5 0 0 0 7 7l1.5-1.4',
transfer:'M3 7h17l-4-4 M21 17H4l4 4 M20 7l-4 4 M4 17l4-4',
add:'M12 5v14M5 12h14',x:'M6 6l12 12M6 18 18 6',refresh:'M20 8a9 9 0 1 0 .5 7 M20 3v5h-5',
down:'M12 3v15M6 12l6 6 6-6 M5 21h14',arrow:'M5 12h14M13 6l6 6-6 6',prev:'M15 5l-7 7 7 7',next:'M9 5l7 7-7 7',
search:'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0M15 15l6 6',
layers:'M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5',
calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2 M3 10h18M8 3v4 M16 3v4',
menu:'M3 6h18M3 12h18M3 18h18',logout:'M10 4H5q-2 0-2 2v12q0 2 2 2h5 M10 12h11l-5-5 M21 12l-5 5',
edit:'M14 5l5 5M3 21l5-1L21 7q1-1 0-2l-2-2q-1-1-2 0L4 16z',check:'M4 12l5 5L20 6',
key:'M21 8a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 12l-9 9M4 20l3 2M7 17l3 2',
more:'M5 12h.1m6.9 0h.1m6.9 0h.1',open:'M8 6H4v14h14v-4 M11 13L21 3M14 3h7v7',
clock:'M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 6v6l4 2',
book:'M6 3h14v18H6q-3 0-3-2V6q0-3 3-3Z M3 18q0-2 3-2h14M8 7h7M8 11h4',
cpu:'M5 5H19V19H5zM9 9h6v6H9zM9 2v3 M15 2v3 M9 19v3 M15 19v3 M2 9h3 M2 15h3 M19 9h3 M19 15h3',
pulse:'M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M5 6q-5 6 0 12 M19 6q5 6 0 12'
}
// A button or its neighbouring text supplies the accessible name, including in RTL.
export function icon(name, size=19) {
 const key=typeof name==='string' && Object.hasOwn(paths,name) ? name : 'open'
 const s=Number.isInteger(size) && size>0 && size<=256 ? size : 19
 const weight=key==='more'?3.4:s<=15?2:1.75
 const tint=['person','admin','lock','personAdd','personOk','personEdit'].includes(key)
 return `<svg aria-hidden="true" focusable="false" class="ico i-${key}" width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${weight}" stroke-linejoin="round" stroke-linecap="round"><path d="${paths[key]}"${tint?' fill="currentColor" fill-opacity=".13"':''}/></svg>`
}
