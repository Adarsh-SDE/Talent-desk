/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_DEV_PROXY_TARGET: string;
  readonly VITE_MAX_UPLOAD_MB: string;
  readonly VITE_SHOW_DEMO_HINT: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
