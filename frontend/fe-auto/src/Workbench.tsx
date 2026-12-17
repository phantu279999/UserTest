import {useEffect, useState} from 'react';
import LegacyBuilder from './App';
import './Workbench.css';
type Mode='web'|'api'|'performance';
type Step={type:string; locator:string; value:string; locator_type:string};
type Job={id:string;state:string;mode:string;log:string;report:string|null};
export default function Workbench(){
 const [legacy,setLegacy]=useState(false),[mode,setMode]=useState<Mode>('web'),[engine,setEngine]=useState('selenium');
 const [url,setUrl]=useState('http://127.0.0.1:8000'),[method,setMethod]=useState('GET'),[body,setBody]=useState(''),[headers,setHeaders]=useState('{}');
 const [status,setStatus]=useState(200),[jsonPath,setJsonPath]=useState(''),[jsonExpected,setJsonExpected]=useState('"ok"');
 const [users,setUsers]=useState(5),[rate,setRate]=useState(1),[duration,setDuration]=useState(20),[p95,setP95]=useState(1000),[errors,setErrors]=useState(1),[path,setPath]=useState('/health');
 const [steps,setSteps]=useState<Step[]>([{type:'verify',locator:'',value:'Home',locator_type:'id'}]);
 const [token,setToken]=useState(''),[caps,setCaps]=useState<Record<string,boolean>>({}),[message,setMessage]=useState(''),[jobs,setJobs]=useState<Job[]>([]),[busy,setBusy]=useState(false);
 const [advanced,setAdvanced]=useState(''),[useAdvanced,setUseAdvanced]=useState(false);
 useEffect(()=>{let alive=true;fetch('/api/session').then(r=>r.json()).then(d=>{if(alive){setToken(d.token);setCaps(d.capabilities)}}).catch(()=>setMessage('Hãy mở giao diện bằng python start.py.'));
 const refresh=()=>fetch('/api/jobs').then(r=>r.json()).then(d=>{if(alive&&Array.isArray(d))setJobs(d)}).catch(()=>{});
 refresh();const timer=setInterval(refresh,1500);return()=>{alive=false;clearInterval(timer)}},[]);
 function config(){
  if(useAdvanced)return JSON.parse(advanced);
  const assertions:Record<string,unknown>[]=[{type:'status',value:status}];
  if(jsonPath)assertions.push({type:'json',path:jsonPath,value:JSON.parse(jsonExpected)});
  if(mode==='performance')return {host:url,users,spawn_rate:rate,duration_seconds:duration,think_time:[1,2],thresholds:{p95_ms:p95,failure_rate:errors/100},scenarios:[{name:'API scenario',weight:1,requests:[{method,path,headers:JSON.parse(headers),...(body?{json:JSON.parse(body)}:{}),expected_status:status,...(jsonPath?{expected_json:{[jsonPath]:JSON.parse(jsonExpected)}}:{})}]}]};
  const action=mode==='api'?[{type:'api_request',url,method,headers:JSON.parse(headers),...(body?{json:JSON.parse(body)}:{}),assertions}]:[
   {type:'get_domain',value:url},...steps.map(step=>step.type==='verify'?{type:'verify',result:{type:'title',value:step.value}}:{type:step.type,locator:step.locator,locator_type:step.locator_type,...(['input','clear_and_input','input_enter'].includes(step.type)?{value:step.value}:{})})];
  return {run:['user_case'],user_case:{action}};
 }
 async function send(run:boolean){setBusy(true);try{const response=await fetch(run?'/api/run':'/api/validate',{method:'POST',headers:{'Content-Type':'application/json','X-Workbench-Token':token},body:JSON.stringify({mode,engine,config:config()})});const result=await response.json();if(!response.ok)throw Error(result.error);setMessage(run?'Đã bắt đầu chạy. Kết quả xuất hiện bên dưới.':'Cấu hình hợp lệ.');}catch(e){setMessage(String(e))}finally{setBusy(false)}}
 function exportConfig(){try{const blob=new Blob([JSON.stringify(config(),null,2)],{type:'application/json'});const link=document.createElement('a');link.href=URL.createObjectURL(blob);link.download=mode+'-config.json';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000)}catch(e){setMessage(String(e))}}
 if(legacy)return <><button onClick={()=>setLegacy(false)}>← Workbench</button><LegacyBuilder/></>;
 return <main className="wb"><header><div><span className="eyebrow">USERTEST · LOCAL WORKBENCH</span><h1>Tạo test. Chạy thử. Đọc kết quả.</h1><p>Web, API và tải API trong cùng một nơi — chạy trên máy của bạn.</p></div><button className="secondary" onClick={()=>setLegacy(true)}>Mở builder nâng cao</button></header>
 <nav>{(['web','api','performance'] as Mode[]).map(m=><button className={mode===m?'active':'secondary'} key={m} onClick={()=>{setMode(m);setUseAdvanced(false);setMessage('')}}>{m==='web'?'Web / Frontend':m==='api'?'API chức năng':'Performance API'}</button>)}</nav>
 <div className="layout"><section className="panel"><h2>1. Cấu hình bài test</h2>
 <label>{mode==='performance'?'Host API (không kèm path)':'Địa chỉ '+(mode==='web'?'trang web':'API')}<input value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://your-test-environment.example" /></label>
 {mode==='web'?<><label>Engine<select value={engine} onChange={e=>setEngine(e.target.value)}><option value="selenium">Selenium · Chrome headless</option><option value="playwright">Playwright · Chromium headless</option></select></label>
 <p>Các bước chạy sau khi mở trang:</p>{steps.map((step,index)=><div className="step" key={index}><b>Bước {index+1}</b><select aria-label={`Hành động ${index+1}`} value={step.type} onChange={e=>setSteps(steps.map((s,i)=>i===index?{...s,type:e.target.value}:s))}>{Object.entries({click:'Nhấn',clear_and_input:'Điền dữ liệu',input_enter:'Nhập và Enter',verify:'Kiểm tra tiêu đề trang'}).map(([v,t])=><option key={v} value={v}>{t}</option>)}</select>
 {step.type!=='verify'&&<><select aria-label="Kiểu locator" value={step.locator_type} onChange={e=>setSteps(steps.map((s,i)=>i===index?{...s,locator_type:e.target.value}:s))}><option value="id">ID</option><option value="css selector">CSS</option><option value="xpath">XPath</option></select><input aria-label="Locator" placeholder="Locator" value={step.locator} onChange={e=>setSteps(steps.map((s,i)=>i===index?{...s,locator:e.target.value}:s))}/></>}
 {step.type!=='click'&&<input aria-label="Giá trị" placeholder={step.type==='verify'?'Tiêu đề mong đợi':'Giá trị nhập'} value={step.value} onChange={e=>setSteps(steps.map((s,i)=>i===index?{...s,value:e.target.value}:s))}/>}
 <button className="secondary" onClick={()=>setSteps(steps.filter((_,i)=>i!==index))}>Xóa</button></div>)}<button className="secondary" onClick={()=>setSteps([...steps,{type:'click',locator:'',locator_type:'id',value:''}])}>+ Thêm bước</button></>:<>
 <div className="fields"><label>HTTP method<select value={method} onChange={e=>setMethod(e.target.value)}>{['GET','POST','PUT','PATCH','DELETE','HEAD','OPTIONS'].map(m=><option key={m}>{m}</option>)}</select></label><label>Status mong đợi<input type="number" value={status} onChange={e=>setStatus(Number(e.target.value))}/></label></div>
 {mode==='performance'&&<label>Path endpoint<input value={path} onChange={e=>setPath(e.target.value)}/></label>}
 <label>Headers (JSON)<textarea value={headers} onChange={e=>setHeaders(e.target.value)}/></label><label>Body JSON (để trống nếu không dùng)<textarea value={body} onChange={e=>setBody(e.target.value)}/></label>
 <div className="fields"><label>Trường JSON cần kiểm tra (tùy chọn)<input placeholder="status hoặc items.0.id" value={jsonPath} onChange={e=>setJsonPath(e.target.value)}/></label><label>Giá trị mong đợi dạng JSON<input value={jsonExpected} onChange={e=>setJsonExpected(e.target.value)}/></label></div>
 </>}
 {mode==='performance'&&<><h3>Mức tải và ngưỡng chấp nhận</h3><div className="fields">{[['User đồng thời',users,setUsers],['Tăng user/giây',rate,setRate],['Thời lượng (giây)',duration,setDuration],['p95 tối đa (ms)',p95,setP95],['Tỷ lệ lỗi tối đa (%)',errors,setErrors]].map(([label,value,setter])=><label key={String(label)}>{String(label)}<input type="number" min="0" value={Number(value)} onChange={e=>(setter as (v:number)=>void)(Number(e.target.value))}/></label>)}</div><p>p95/tỷ lệ lỗi áp dụng toàn bộ request, gồm thời gian tăng tải. Chỉ chạy trên môi trường được phép.</p></>}
 <details><summary>Nhập cấu hình có sẵn / chỉnh JSON nâng cao</summary><input type="file" accept=".json" onChange={async e=>{const f=e.target.files?.[0];if(f){setAdvanced(await f.text());setUseAdvanced(true)}}}/><label><input type="checkbox" checked={useAdvanced} onChange={e=>setUseAdvanced(e.target.checked)}/> Sử dụng JSON bên dưới thay cho form</label><textarea rows={12} value={advanced} onChange={e=>setAdvanced(e.target.value)}/><p>Chọn đúng tab trước khi import. JSON chỉ được kiểm tra, chưa chuyển ngược thành form.</p></details>
 </section><aside className="panel"><h2>2. Kiểm tra và chạy</h2><p>Dependency: {Object.entries(caps).map(([k,v])=>`${k}: ${v?'đã cài':'chưa cài'}`).join(' · ')||'Đang kiểm tra…'}</p><p>Playwright cần cài thêm browser bằng <code>python -m playwright install chromium</code>.</p>
 <div className="actions"><button disabled={!token||busy} onClick={()=>send(false)}>Kiểm tra cấu hình</button><button disabled={!token||busy||jobs.some(j=>j.state==='running')} onClick={()=>send(true)}>Chạy test</button><button className="secondary" onClick={exportConfig}>Xuất JSON</button></div><p role="status" className="message">{message}</p><p>Không lưu bản nháp tự động. Hãy xuất JSON trước khi rời trang. Cấu hình và báo cáo của lần chạy được lưu tại thư mục runs trên máy, chưa có cơ chế che secret.</p>
 <h2>3. Kết quả</h2>{[...jobs].reverse().map(job=><article className="job" key={job.id}><strong>{job.mode} · {job.state==='running'?'Đang chạy':job.state==='passed'?'Đạt':'Không đạt'}</strong><small>{job.id.slice(0,8)}</small>{job.report&&<a href={job.report} target="_blank" rel="noreferrer">Mở báo cáo HTML ↗</a>}<details><summary>Log thực thi</summary><pre>{job.log||'Đang khởi động…'}</pre></details></article>)}{!jobs.length&&<p>Chưa có lần chạy trong phiên này.</p>}</aside></div></main>
}
