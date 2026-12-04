import {createContext,useCallback,useContext,useEffect,useMemo,useState} from "react";
import {apiRequest} from "../services/api";
const AuthContext=createContext(null), STORAGE_KEY="helpdeskai.session";
function readSession(){try{return JSON.parse(sessionStorage.getItem(STORAGE_KEY)||"null");}catch{return null;}}
export function AuthProvider({children}){
 const [session,setSession]=useState(readSession);
 useEffect(()=>{if(session)sessionStorage.setItem(STORAGE_KEY,JSON.stringify(session));else sessionStorage.removeItem(STORAGE_KEY);},[session]);
 const login=useCallback(async(email,password)=>{
  const result=await apiRequest("/auth/login/",{method:"POST",body:{email,password}});
  const companies=result.companies||[];
  if(!companies.length)throw new Error("Your account is not connected to an active company. Ask your company administrator for an invitation.");
  if(companies.length>1)return {requiresCompanySelection:true,companies,user:result.user,tokens:result.tokens};
  const next={user:result.user,company:companies[0],access:result.tokens.access,refresh:result.tokens.refresh};setSession(next);return {requiresCompanySelection:false,session:next};
 },[]);
 const selectCompany=useCallback((company,user,tokens)=>{const next={user,company,access:tokens.access,refresh:tokens.refresh};setSession(next);return next;},[]);
 const logout=useCallback(()=>setSession(null),[]);
 const value=useMemo(()=>({session,login,selectCompany,logout,isAuthenticated:Boolean(session?.access&&session?.company?.id)}),[session,login,selectCompany,logout]);
 return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error("useAuth must be used inside AuthProvider");return value;}