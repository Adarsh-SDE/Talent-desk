import { createContext, useContext } from "react";

/** @typedef {{id:number,email:string,role:"recruiter"|"viewer"}} AuthUser */
/** @typedef {{user:AuthUser|null,isReady:boolean,login:(email:string,password:string)=>Promise<void>,logout:()=>void}} AuthContextValue */

export const AuthContext = createContext(null);

/** Reads the current authentication context. */
export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
