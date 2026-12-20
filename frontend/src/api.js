export const API_BASE=import.meta.env.VITE_API_BASE_URL;
export const getToken=()=>localStorage.getItem('toyland-access');
export const setTokens=(a,r)=>{if(a)localStorage.setItem('toyland-access',a);if(r)localStorage.setItem('toyland-refresh',r)};
export const clearTokens=()=>{localStorage.removeItem('toyland-access');localStorage.removeItem('toyland-refresh')};
async function readResponse(res){if(res.status===204)return null;const raw=await res.text();try{return raw?JSON.parse(raw):null}catch{return raw}}
async function send(path,options,token){const headers={'Content-Type':'application/json',...(options.headers||{})};if(token)headers.Authorization=`Bearer ${token}`;return fetch(`${API_BASE}${path}`,{...options,headers,credentials:'include'})}
function throwResponse(res,data){const error=new Error(data?.detail||'Something went wrong. Please try again.');error.status=res.status;error.data=data;throw error}
export async function request(path,options={}){
  let token=getToken();
  let res=await send(path,options,token);
  const refresh=localStorage.getItem('toyland-refresh');
  const isAuthRequest=path.startsWith('/api/users/login/')||path.startsWith('/api/users/register/')||path.startsWith('/api/users/token/refresh/')||path.startsWith('/api/users/logout/');
  if(res.status===401&&!isAuthRequest&&refresh){
    const renewed=await fetch(`${API_BASE}/api/users/token/refresh/`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh}),credentials:'include'});
    const renewalData=await readResponse(renewed);
    if(renewed.ok&&renewalData?.access){token=renewalData.access;setTokens(token,refresh);res=await send(path,options,token)}
    // Keep the signed-in account state when credentials cannot be renewed.
    // Only the explicit sign-out action should clear the saved account.
  }
  const data=await readResponse(res);
  if(!res.ok)throwResponse(res,data);
  return data;
}
