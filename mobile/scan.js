const camera=byId('camera'), notice=byId('notice')
let session=null, stream=null
function acceptFrame(raw){
 let data
 try{data=JSON.parse(raw)}catch{return}
 if(!Array.isArray(data)||data.length!==6)return
 const [tag,key,index,total,kind,line]=data
 if(tag!=='dogovor19'||typeof key!=='string'||!Number.isSafeInteger(total)||total<0||typeof line!=='string')return
 if(!session||session.key!==key)session={key,total,parts:new Map(),start:false,end:false}
 if(total!==session.total)return
 if(kind==='start'&&index===0)session.start=true
 if(kind==='end'&&index===total+1)session.end=true
 if(['H','J'].includes(kind)&&Number.isInteger(index)&&index>0&&index<=total)session.parts.set(index,[kind,line])
 notice.textContent='Получено '+session.parts.size+' из '+total+' · '+(session.start?'Начало ✓ ':'Ожидается начало ')+(session.end?'Конец ✓':'Ожидается конец')
 byId('apply').disabled=!(session.start&&session.end&&session.parts.size===total)
}
function stopCamera(){
 if(stream)stream.getTracks().forEach(track=>track.stop())
 stream=null
 camera.srcObject=null
 camera.hidden=true
 byId('scan').textContent='Начать передачу'
}
byId('scan').onclick=async()=>{
 if(stream)return stopCamera()
 try{
  stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'}}})
  camera.srcObject=stream
  camera.hidden=false
  await camera.play()
  byId('scan').textContent='Остановить камеру'
  const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{willReadFrequently:true})
  function read(){
   if(!stream)return
   canvas.width=Math.min(900,camera.videoWidth)
   canvas.height=Math.round(canvas.width*camera.videoHeight/camera.videoWidth)
   ctx.drawImage(camera,0,0,canvas.width,canvas.height)
   const frame=jsQR(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height)
   if(frame)acceptFrame(frame.data)
   if(!byId('apply').disabled)return stopCamera()
   setTimeout(read,250)
  }
  read()
 }catch{
  stopCamera()
  notice.textContent='Камера недоступна. Проверьте разрешение и откройте сайт через HTTPS.'
 }
}
byId('apply').onclick=()=>{
 if(!session||byId('apply').disabled||!confirm('Заменить историю и журнал телефона данными компьютера?'))return
 const history=[],log=[]
 for(let i=1;i<=session.total;i++){
  const [kind,line]=session.parts.get(i)
  if(kind==='H')history.push(line)
  else log.push(line)
 }
 records=history
 journal=log
 save('INFO Передача завершена')
 notice.textContent='Получено записей истории: '+history.length+', строк журнала: '+log.length
 session=null
 byId('apply').disabled=true
 stopCamera()
}
window.addEventListener('pagehide',stopCamera)
byId('showlog').onclick=()=>byId('log').textContent=journal.join('\n')||'Журнал пуст'
