// Run from the project root with sharp 0.34.5 when replacing source sheets.
// Output is checked in so neither Docker nor the application needs Sharp.
const sharp=require('sharp')
const fs=require('node:fs')
;(async()=>{
 fs.mkdirSync('frontend/tiles',{recursive:true})
 for(const name of ['mains','bowls','plates','mains-alt','bowls-alt','plates-alt']){
  const sheet=sharp('frontend/food/'+name+'.jpg')
  const {width,height}=await sheet.metadata()
  for(let i=0;i<16;i++){
   if(name.startsWith('plates')&&(i===14||i===13&&name==='plates'))continue
   const left=Math.round(i%4*width/4),top=Math.round(Math.floor(i/4)*height/4)
   await sheet.clone().extract({left,top,width:Math.floor(width/4),height:Math.floor(height/4)})
    .resize({width:384,withoutEnlargement:true}).webp({quality:79})
    .toFile('frontend/tiles/'+name+'-'+i+'.webp')
  }
 }
 await sharp('frontend/landmarks.jpg').resize({width:576,withoutEnlargement:true})
  .webp({quality:78}).toFile('frontend/cities.webp')
})()
