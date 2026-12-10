import { useCallback, useEffect, useState } from "react";
import { ErroApi, api } from "./api";
import { Login } from "./componentes/Login";
import { Painel } from "./componentes/Painel";
import { useTema } from "./tema";
import type { Usuario } from "./tipos";

type Sessao =
  | { estado: "verificando" }
  | { estado: "fora"; aviso?: string }
  | { estado: "dentro"; usuario: Usuario }
  | { estado: "erro"; mensagem: string };

export function App() {
  const [sessao, setSessao] = useState<Sessao>({ estado: "verificando" });
  useTema(); // aplica o tema também na tela de login

  const verificar = useCallback(() => {
    setSessao({ estado: "verificando" });
    api
      .eu()
      .then((usuario) => setSessao({ estado: "dentro", usuario }))
      .catch((e) => {
        if (e instanceof ErroApi && e.status === 401) setSessao({ estado: "fora" });
        else setSessao({ estado: "erro", mensagem: e instanceof ErroApi ? e.message : String(e) });
      });
  }, []);

  useEffect(verificar, [verificar]);

  const expirou = useCallback(
    () => setSessao({ estado: "fora", aviso: "Sua sessão terminou. Entre de novo." }),
    [],
  );
  const saiu = useCallback(() => setSessao({ estado: "fora" }), []);

  switch (sessao.estado) {
    case "verificando":
      return <div className="carregando">Carregando…</div>;
    case "erro":
      return (
        <div className="carregando" style={{ flexDirection: "column", gap: 16 }} role="alert">
          <span>{sessao.mensagem}</span>
          <button type="button" className="botao-principal" onClick={verificar}>
            Tentar de novo
          </button>
        </div>
      );
    case "fora":
      return (
        <Login
          aviso={sessao.aviso}
          aoEntrar={(usuario) => setSessao({ estado: "dentro", usuario })}
        />
      );
    case "dentro":
      return <Painel usuario={sessao.usuario} aoSair={saiu} aoSessaoExpirar={expirou} />;
  }
}
