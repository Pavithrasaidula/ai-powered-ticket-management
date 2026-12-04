import {useCallback,useEffect,useRef,useState} from "react";
import {Headset,Mail,Lock,Eye,EyeOff,ArrowRight,ShieldCheck,Sparkles} from "lucide-react";
import {useAuth} from "../context/AuthContext";
import "../Login.css";

function Login({onRegister,onForgotPassword}){
 const {login,googleLogin,selectCompany}=useAuth();
 const googleButtonRef=useRef(null);
 const [showPassword,setShowPassword]=useState(false);
 const [email,setEmail]=useState("");
 const [password,setPassword]=useState("");
 const [loading,setLoading]=useState(false);
 const [googleLoading,setGoogleLoading]=useState(false);
 const [error,setError]=useState("");
 const [pending,setPending]=useState(null);
 const clientId=import.meta.env.VITE_GOOGLE_CLIENT_ID;

 const handleGoogleCredential=useCallback(async(response)=>{
  if(!response?.credential){setError("Google did not return an ID token. Please try again.");return;}
  setError("");setGoogleLoading(true);
  try{
   const result=await googleLogin(response.credential);
   if(result.requiresCompanySelection)setPending(result);
  }catch(err){setError(err.message||"Google sign-in failed. Please try again.");}
  finally{setGoogleLoading(false);}
 },[googleLogin]);

 useEffect(()=>{
  if(!clientId||!googleButtonRef.current)return;
  let active=true;
  const renderButton=()=>{
   if(!active||!window.google?.accounts?.id||!googleButtonRef.current)return;
   window.google.accounts.id.initialize({client_id:clientId,callback:handleGoogleCredential,auto_select:false});
   googleButtonRef.current.innerHTML="";
   window.google.accounts.id.renderButton(googleButtonRef.current,{type:"standard",theme:"outline",size:"large",shape:"rectangular",text:"continue_with",width:360,logo_alignment:"left"});
  };
  let script=document.querySelector('script[src="https://accounts.google.com/gsi/client"]');
  if(window.google?.accounts?.id)renderButton();
  else if(script)script.addEventListener("load",renderButton);
  else{
   script=document.createElement("script");
   script.src="https://accounts.google.com/gsi/client";
   script.async=true;script.defer=true;script.onload=renderButton;
   document.head.appendChild(script);
  }
  return ()=>{active=false;script?.removeEventListener?.("load",renderButton);};
 },[clientId,handleGoogleCredential]);

 const handleLogin=async e=>{
  e.preventDefault();setError("");setLoading(true);
  try{const result=await login(email.trim(),password);if(result.requiresCompanySelection)setPending(result);}
  catch(err){setError(err.message||"Unable to sign in. Please try again.");}
  finally{setLoading(false);}
 };
 const handleCompanySelect=e=>{
  const company=pending.companies.find(item=>String(item.id)===e.target.value);
  if(company)selectCompany(company,pending.user,pending.tokens);
 };
 return <div className="login-page">
  <div className="login-left">
   <div className="login-brand"><div className="login-brand-icon"><Headset size={25}/></div><span>HelpDesk<span className="brand-highlight">AI</span></span></div>
   <div className="login-content"><div className="login-tag"><Sparkles size={15}/>Smart Support. Simplified.</div><h1>Welcome back to smarter support.</h1><p>Manage tickets, support customers, and resolve issues faster with your AI-powered helpdesk platform.</p><div className="login-feature"><ShieldCheck size={20}/><div><strong>Secure workspace</strong><span>Your support data stays protected.</span></div></div></div>
   <div className="login-footer">© 2026 HelpDeskAI. All rights reserved.</div>
  </div>
  <div className="login-right"><div className="login-form-wrapper">
   <div className="mobile-login-brand"><Headset size={23}/> HelpDeskAI</div>
   <div className="login-heading"><h2>{pending?"Choose your workspace":"Sign in to your account"}</h2><p>{pending?"Select the company workspace you want to open.":"Welcome back! Choose how you want to sign in."}</p></div>
   {pending?<div className="login-company-picker"><label htmlFor="companyChoice">Company workspace</label><select id="companyChoice" defaultValue="" onChange={handleCompanySelect}><option value="" disabled>Select a company</option>{pending.companies.map(c=><option key={c.id} value={c.id}>{c.name} — {c.role.replaceAll("_"," ")}</option>)}</select><button type="button" className="login-submit" onClick={()=>setPending(null)}>Back to sign in</button></div>:
   <>
    <div className="google-auth-section">
     {clientId?<><div className="google-button-shell"><div ref={googleButtonRef}/></div>{googleLoading&&<p className="google-loading">Signing in with Google...</p>}</>:
      <div className="google-config-warning">Google Sign-In needs <code>VITE_GOOGLE_CLIENT_ID</code> in <code>frontend/.env</code>.</div>}
    </div>
    <div className="login-divider"><span>OR CONTINUE WITH EMAIL</span></div>
    <form onSubmit={handleLogin}>
     <label htmlFor="email">Email address</label>
     <div className="login-input-box"><Mail size={19}/><input id="email" type="email" placeholder="you@company.com" value={email} onChange={e=>setEmail(e.target.value)} required autoComplete="username"/></div>
     <div className="password-label"><label htmlFor="password">Password</label><button type="button" className="text-link" onClick={onForgotPassword}>Forgot password?</button></div>
     <div className="login-input-box"><Lock size={19}/><input id="password" type={showPassword?"text":"password"} placeholder="Enter your password" value={password} onChange={e=>setPassword(e.target.value)} required autoComplete="current-password"/><button type="button" className="password-toggle" onClick={()=>setShowPassword(!showPassword)} aria-label="Toggle password visibility">{showPassword?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>
     {error&&<p className="auth-error" role="alert">{error}</p>}
     <button type="submit" className="login-submit" disabled={loading}>{loading?"Signing in...":<>Sign in <ArrowRight size={19}/></>}</button>
    </form>
   </>}
   {error&&pending&&<p className="auth-error" role="alert">{error}</p>}
   <p className="signup-text">Don't have an account? <button type="button" className="text-link" onClick={onRegister}>Create account</button></p>
  </div></div>
 </div>;
}
export default Login;
