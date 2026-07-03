import "@/index.css";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { useAuth } from "@/hooks/useAuth";
import { HomePage } from "@/pages/HomePage";
import { LoginPage } from "@/pages/LoginPage";
import type { UserRead } from "@/types/api";

function UserAvatar({ user }: { user: UserRead }) {
  if (user.avatar_url) {
    return (
      <img
        src={user.avatar_url}
        alt={user.name}
        className="header-avatar"
        onError={(e) => {
          const img = e.currentTarget;
          img.style.display = "none";
          img.nextElementSibling?.removeAttribute("style");
        }}
      />
    );
  }
  return (
    <span className="header-avatar header-avatar--initials">
      {user.name.charAt(0).toUpperCase()}
    </span>
  );
}

export function App() {
  const { user, loading, logout } = useAuth();

  return (
    <BrowserRouter>
      <header className="site-header">
        <Link to="/" className="site-logo">ShortLinks</Link>
        <nav className="site-nav">
          {!loading && user ? (
            <>
              <UserAvatar user={user} />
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
