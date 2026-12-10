/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** URL do servidor quando o app não é servido por ele (app Android). Vazio: mesma origem. */
  readonly VITE_API_URL?: string;
}
