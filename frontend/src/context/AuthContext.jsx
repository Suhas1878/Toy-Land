import {createContext,useContext,useEffect,useState} from 'react';import{request,getToken,setTokens,clearTokens}from'../api';
const Auth=createContext(null);export const useAuth=()=>useContext(Auth);
export function AuthProvider({children}){const [user,setUser]=useState(()=>JSON.parse(localStorage.getItem('toyland-user')||'null'));
useEffect(()=>{if(getToken()&&!user)request('/api/users/profile/').then(u=>{setUser(u);localStorage.setItem('toyland-user',JSON.stringify(u))}).catch(()=>{})},[]);
async function signIn(username,password){const d=await request('/api/users/login/',{method:'POST',body:JSON.stringify({username,password})});setTokens(d.access,d.refresh);setUser(d.user);localStorage.setItem('toyland-user',JSON.stringify(d.user));return d}
async function signOut(){try{await request('/api/users/logout/',{method:'POST'})}finally{clearTokens();localStorage.removeItem('toyland-user');setUser(null)}}
return <Auth.Provider value={{user,signIn,signOut,setUser}}>{children}</Auth.Provider>}
