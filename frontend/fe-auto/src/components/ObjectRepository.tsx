export type SharedObject = { locator: string; locator_type: string };
export type Objects = Record<string, SharedObject>;
export default function ObjectRepository({objects, onChange}: {objects: Objects; onChange: (value: Objects) => void}) {
  return <details className="p-3 border border-slate-600 text-slate-200">
    <summary>Đối tượng dùng chung ({Object.keys(objects).length})</summary>
    <p>Đặt tên dễ hiểu, ví dụ: Ô tài khoản. Sửa locator tại đây áp dụng cho mọi bước tham chiếu.</p>
    {Object.entries(objects).map(([name, item]) => <div key={name} className="flex gap-2 my-2">
      <strong>{name}</strong>
      <select className="bg-slate-800" value={item.locator_type} onChange={e => onChange({...objects, [name]: {...item, locator_type:e.target.value}})}>
        {['xpath','id','css selector','name','link text'].map(t=><option key={t}>{t}</option>)}
      </select>
      <input aria-label={`Locator ${name}`} className="bg-slate-800" value={item.locator} onChange={e=>onChange({...objects,[name]:{...item,locator:e.target.value}})} />
    </div>)}
    <button type="button" onClick={()=>{const name=window.prompt('Tên đối tượng mới');if(name?.trim() && !Object.hasOwn(objects,name.trim()))onChange({...objects,[name.trim()]:{locator:'',locator_type:'id'}});}}>+ Thêm đối tượng</button>
  </details>;
}
