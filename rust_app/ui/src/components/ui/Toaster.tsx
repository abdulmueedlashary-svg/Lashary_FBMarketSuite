import { Toaster, toast } from "sonner";

export { toast };

export function AppToaster({ dark }: { dark: boolean }) {
  return (
    <Toaster
      position="bottom-right"
      theme={dark ? "dark" : "light"}
      richColors
      closeButton
      toastOptions={{
        style: {
          backgroundColor: "var(--surface-elevated)",
          borderColor: "var(--border-strong)",
          color: "var(--text)",
          fontSize: "12.5px",
        },
      }}
    />
  );
}
