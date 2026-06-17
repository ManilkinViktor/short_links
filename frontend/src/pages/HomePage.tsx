import { LinkCard } from "@/components/LinkCard";
import { LinkForm } from "@/components/LinkForm";
import { UserLinksList } from "@/components/UserLinksList";
import { useAuth } from "@/hooks/useAuth";
import { useCreateLink } from "@/hooks/useLinks";
import { useUserLinks } from "@/hooks/useUserLinks";

export function HomePage() {
  const { user, loading: authLoading } = useAuth();
  const isAuth = !authLoading && user !== null;

  const { links, loading: linksLoading, prepend, remove } = useUserLinks(isAuth);
  const { link, error, loading, create } = useCreateLink(isAuth ? prepend : undefined);

  return (
    <main className="container">
      <h1 className="title">ShortLinks</h1>
      <p className="subtitle">Сократите любую ссылку мгновенно</p>

      <LinkForm onSubmit={create} loading={loading} />

      {error && <p className="error">{error}</p>}
      {link && !isAuth && <LinkCard link={link} />}

      {isAuth ? (
        <UserLinksList links={links} loading={linksLoading} onRemove={remove} />
      ) : (
        <p className="limit-note">Без регистрации: до 5 ссылок в час · Срок жизни: 7 дней</p>
      )}
    </main>
  );
}
