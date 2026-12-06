import { useEffect, useState } from "react";

type NotificationTone = "success" | "error" | "info";

type NotificationToastProps = {
  message: string;
  tone?: NotificationTone;
  onDismiss: () => void;
};

export default function NotificationToast({
  message,
  tone = "info",
  onDismiss,
}: NotificationToastProps) {
  const [isDismissing, setIsDismissing] = useState(false);

  useEffect(() => {
    if (!message) return undefined;
    setIsDismissing(false);
    const timer = window.setTimeout(() => setIsDismissing(true), 4500);
    const removalTimer = window.setTimeout(onDismiss, 4800);
    return () => {
      window.clearTimeout(timer);
      window.clearTimeout(removalTimer);
    };
  }, [message, onDismiss]);

  if (!message) return null;

  function dismiss() {
    setIsDismissing(true);
    window.setTimeout(onDismiss, 300);
  }

  return (
    <div
      className={`notification-toast notification-${tone}${isDismissing ? " is-dismissing" : ""}`}
      role={tone === "error" ? "alert" : "status"}
    >
      <span>{message}</span>
      <button
        className="toast-dismiss"
        type="button"
        aria-label="Dismiss notification"
        onClick={dismiss}
      >
        ×
      </button>
    </div>
  );
}

