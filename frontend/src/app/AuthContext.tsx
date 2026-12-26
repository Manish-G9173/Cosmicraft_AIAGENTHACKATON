import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { TOKEN_STORAGE_KEY } from "@/services/apiClient";
import { claimApi } from "@/services/claimApi";
import type { AuthUser } from "@/types/domain";

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  language: "en" | "hi";
  setLanguage: (lang: "en" | "hi") => void;
  setSession: (token: string, user: AuthUser) => void;
  refreshUser: () => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [language, setLanguageState] = useState<"en" | "hi">("en");

  const setLanguage = (lang: "en" | "hi") => {
    setLanguageState(lang);
    localStorage.setItem("claimsaathi_lang", lang);
  };

  const refreshUser = async () => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const me = await claimApi.me();
      setUser(me);
      if (me.profile?.preferred_language) {
        setLanguageState(me.profile.preferred_language);
      }
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setUser(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const savedLang = localStorage.getItem("claimsaathi_lang");
    if (savedLang === "hi" || savedLang === "en") setLanguageState(savedLang);
    void refreshUser();
  }, []);

  const setSession = (token: string, nextUser: AuthUser) => {
    localStorage.setItem(TOKEN_STORAGE_KEY, token);
    setUser(nextUser);
    if (nextUser.profile?.preferred_language) {
      setLanguage(nextUser.profile.preferred_language);
    }
  };

  const logout = () => {
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, language, setLanguage, setSession, refreshUser, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
