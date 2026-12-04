import {createContext,useCallback,useContext,useEffect,useMemo,useState} from "react";
import {apiRequest} from "../services/api";
const AuthContext=createContext(null),STORAGE_KEY="helpdeskai.session";
function readSession(){try{return JSON.parse(sessionStorage.getItem(STORAGE_KEY)||"null");}catch{return null;}}
export function AuthProvider({children}){
 const [session,setSession]=useState(readSession);
 useEffect(()=>{if(session)sessionStorage.setItem(STORAGE_KEY,JSON.stringify(session));else sessionStorage.removeItem(STORAGE_KEY);},[session]);
 const activate=useCallback((user,company,tokens)=>{const next={user,company,access:tokens.access,refresh:tokens.refresh};setSession(next);return next;},[]);
 const finishLogin=useCallback(result=>{
  const companies=result.companies||[];
  if(!companies.length)return {requiresCompanyJoin:true,user:result.user,tokens:result.tokens};
  if(companies.length>1)return {requiresCompanySelection:true,companies,user:result.user,tokens:result.tokens};
  return {requiresCompanySelection:false,session:activate(result.user,companies[0],result.tokens)};
 },[activate]);
 const login=useCallback(async(email,password)=>{
  const result=await apiRequest("/auth/login/",{method:"POST",body:{email,password}});
  return finishLogin(result);
 },[finishLogin]);
 const googleLogin=useCallback(async(idToken,companyId)=>{
  const result=await apiRequest("/auth/google/",{method:"POST",body:{id_token:idToken,...(companyId?{company_id:Number(companyId)}:{})}});
  return finishLogin(result);
 },[finishLogin]);
 const joinCompany=useCallback(async({companyId,googleToken,user,tokens})=>{
  if(googleToken)return googleLogin(googleToken,companyId);
  const result=await apiRequest("/auth/join-company/",{method:"POST",token:tokens.access,body:{company_id:Number(companyId)}});
  const next=activate(user,result.company,tokens);
  return {requiresCompanySelection:false,session:next};
 },[activate,googleLogin]);
 const selectCompany=useCallback((company,user,tokens)=>activate(user,company,tokens),[activate]);
 const logout=useCallback(()=>setSession(null),[]);
 const value=useMemo(()=>({session,login,googleLogin,joinCompany,selectCompany,logout,isAuthenticated:Boolean(session?.access&&session?.company?.id)}),[session,login,googleLogin,joinCompany,selectCompany,logout]);
 return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error("useAuth must be used inside AuthProvider");return value;}
