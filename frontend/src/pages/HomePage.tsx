import { LinkCard } from "@/components/LinkCard";
import { LinkForm } from "@/components/LinkForm";
import { useCreateLink } from "@/hooks/useLinks";

export function HomePage() {
  const { link, error, loading, create } = useCreateLink();

  return (
    <main className="container">
      <h1 className="title">Коротко</h1>
      <p className="subtitle">Сократите любую ссылку мгновенно</p>

      <LinkForm onSubmit={create} loading={loading} />

      {error && <p className="error">{error}</p>}
      {link && <LinkCard link={link} />}

      <p className="limit-note">Без регистрации: до 5 ссылок в час · Срок жизни: 7 дней</p>
    </main>
  );
}
