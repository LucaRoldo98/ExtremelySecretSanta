export const statusLabels: Record<string, string> = {
  open: "Waiting for everyone to join…",
  active: "Assignments done!",
};

export function getStatusLabel(status: string): string {
  return statusLabels[status] || status;
}
