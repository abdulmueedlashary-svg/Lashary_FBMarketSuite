import { createContext, createElement, useContext, useState, type ReactNode } from "react";

export interface SmsSessionState {
  apiKey: string;
  country: string;
  service: string;
  orderId: string;
  phone: string;
  otp: string;
}

interface AppStoreValue {
  sms: SmsSessionState;
  setSms: (patch: Partial<SmsSessionState>) => void;
  headless: boolean;
  setHeadless: (v: boolean) => void;
}

const AppStoreContext = createContext<AppStoreValue | null>(null);

export function AppStoreProvider({ children }: { children: ReactNode }) {
  const [sms, setSmsState] = useState<SmsSessionState>({
    apiKey: "",
    country: "US",
    service: "fb",
    orderId: "",
    phone: "",
    otp: "",
  });
  const [headless, setHeadless] = useState(false);

  const setSms = (patch: Partial<SmsSessionState>) =>
    setSmsState((prev) => ({ ...prev, ...patch }));

  return createElement(
    AppStoreContext.Provider,
    { value: { sms, setSms, headless, setHeadless } },
    children,
  );
}

export function useAppStore(): AppStoreValue {
  const ctx = useContext(AppStoreContext);
  if (!ctx) {
    throw new Error("useAppStore must be used inside AppStoreProvider");
  }
  return ctx;
}
