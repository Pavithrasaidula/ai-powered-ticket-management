const API_BASE=(import.meta.env.VITE_API_BASE_URL||"/api").replace(/\/$/,"");
export class ApiError extends Error{constructor(message,status,data){super(message);this.name="ApiError";this.status=status;this.data=data;}}
async function readResponse(response){const type=response.headers.get("content-type")||"";return type.includes("application/json")?response.json():response.text();}
function errorMessage(data){if(typeof data==="string")return data;if(data?.error)return typeof data.error==="string"?data.error:JSON.stringify(data.error);if(data?.detail)return String(data.detail);if(data&&typeof data==="object")return Object.values(data).flat().map(String).join(" ");return "Request failed.";}
async function refreshAccess(stored){if(!stored?.refresh)return null;const response=await fetch(API_BASE+"/auth/token/refresh/",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({refresh:stored.refresh})});if(!response.ok)return null;const refreshed=await response.json();sessionStorage.setItem("helpdeskai.session",JSON.stringify({...stored,access:refreshed.access}));return refreshed.access;}
export async function apiRequest(path,{token,body,headers={},...options}={}){
 const url=API_BASE+(path.startsWith("/")?path:"/"+path);
 const makeRequest=access=>fetch(url,{...options,headers:{...(body instanceof FormData?{}:{"Content-Type":"application/json"}),...(access?{Authorization:"Bearer "+access}:{}),...headers},...(body!==undefined?{body:body instanceof FormData?body:JSON.stringify(body)}:{})});
 let response=await makeRequest(token);
 if(response.status===401&&token){try{const stored=JSON.parse(sessionStorage.getItem("helpdeskai.session")||"null");let access;if(stored?.access&&stored.access!==token)access=stored.access;else access=await refreshAccess(stored);if(access)response=await makeRequest(access);else sessionStorage.removeItem("helpdeskai.session");}catch{sessionStorage.removeItem("helpdeskai.session");}}
 const data=await readResponse(response);if(!response.ok)throw new ApiError(errorMessage(data),response.status,data);return data;
}
export async function downloadFile(path,token,filename){
 const cleanPath=path.startsWith("/api/")?path.slice(4):path;
 const url=API_BASE+(cleanPath.startsWith("/")?cleanPath:"/"+cleanPath);
 let response=await fetch(url,{headers:token?{Authorization:"Bearer "+token}:{}});
 if(response.status===401){const stored=JSON.parse(sessionStorage.getItem("helpdeskai.session")||"null");const access=await refreshAccess(stored);if(access)response=await fetch(url,{headers:{Authorization:"Bearer "+access}});}
 if(!response.ok){const data=await readResponse(response);throw new ApiError(errorMessage(data),response.status,data);}
 const blob=await response.blob(),objectUrl=URL.createObjectURL(blob),link=document.createElement("a");link.href=objectUrl;link.download=filename||"attachment";document.body.appendChild(link);link.click();link.remove();window.setTimeout(()=>URL.revokeObjectURL(objectUrl),1000);
}
