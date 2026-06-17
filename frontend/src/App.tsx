import "@/index.css";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";

export function App() {
  const { user, loading, logout } = useAuth();

  return (
    <BrowserRouter>
      <header className="site-header">
        <Link to="/" className="site-logo">ShortLinks</Link>
        <nav className="site-nav">
          {!loading && user ? (
            <>
              <span className="auth-name">{user.name}</span>
              <button onClick={logout} className="auth-btn auth-btn--out">Выйти</button>
            </>
          ) : (
            !loading && <Link to="/login" className="auth-btn">Войти</Link>
          )}
        </nav>
      </header>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/login" element={<LoginPage />} />
      </Routes>
    </BrowserRouter>
  );
}
