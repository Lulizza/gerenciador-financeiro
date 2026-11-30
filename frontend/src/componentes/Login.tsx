import { useState } from "react";
import { ErroApi, api } from "../api";
import type { Usuario } from "../tipos";
import { IconeLogo } from "./Icones";

export function Login({ aoEntrar, aviso }: { aoEntrar: (u: Usuario) => void; aviso?: string }) {
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState("");
  const [enviando, setEnviando] = useState(false);

  async function entrar(e: React.FormEvent) {
    e.preventDefault();
    setErro("");
    setEnviando(true);
    try {
      aoEntrar(await api.entrar(email.trim(), senha));
    } catch (err) {
      setErro(err instanceof ErroApi ? err.message : "Não foi possível entrar.");
      setEnviando(false);
    }
  }

  return (
    <div className="login">
      <form onSubmit={entrar} aria-labelledby="titulo-login">
        <div className="logo">
          <div className="logo-marca">
            <IconeLogo />
          </div>
          <span className="titulo logo-nome">Fluxo</span>
        </div>
        <h1 id="titulo-login" className="titulo">
          Entrar
        </h1>
        {aviso && <p className="vazio-texto">{aviso}</p>}
        <label className="campo">
          E-mail
          <input
            type="email"
            autoComplete="username"
            inputMode="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        <label className="campo">
          Senha
          <input
            type="password"
            autoComplete="current-password"
            required
            value={senha}
            onChange={(e) => setSenha(e.target.value)}
          />
        </label>
        {erro && (
          <p className="erro-texto" role="alert">
            {erro}
          </p>
        )}
        <button type="submit" className="botao-principal" disabled={enviando}>
          {enviando ? "Entrando…" : "Entrar"}
        </button>
      </form>
    </div>
  );
}
