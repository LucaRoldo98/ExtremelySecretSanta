import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";
import type { ParticipantAccess } from "./api";

export function useCreateGroup() {
  return useMutation({ mutationFn: (title: string) => api.createGroup(title) });
}

const POLLING_REFETCH_INTERVAL = 5_000;

export function useAdminGroup(groupId: string | undefined, token: string) {
  return useQuery({
    queryKey: ["admin-group", groupId, token],
    queryFn: () => api.getAdminGroup(groupId, token),
    enabled: Boolean(groupId && token),
    refetchInterval: POLLING_REFETCH_INTERVAL,
    refetchOnWindowFocus: true,
  });
}

export function useStartGroup(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.startGroup(groupId, token),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useRotateInviteToken(
  groupId: string | undefined,
  token: string,
) {
  return useMutation({
    mutationFn: () => api.rotateInviteToken(groupId, token),
  });
}

export function useBlockPair(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      firstId,
      secondId,
    }: {
      firstId: string;
      secondId: string;
    }) => api.blockPair(groupId, token, firstId, secondId),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useUnblockPair(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      firstId,
      secondId,
    }: {
      firstId: string;
      secondId: string;
    }) => api.unblockPair(groupId, token, firstId, secondId),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useBlockCircle(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      orderedIds,
      label,
      drawDate,
    }: {
      orderedIds: string[];
      label?: string;
      drawDate?: string;
    }) => api.blockCircle(groupId, token, orderedIds, label, drawDate),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useUnblockCircle(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (circleHash: string) =>
      api.unblockCircle(groupId, token, circleHash),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useRemoveParticipant(
  groupId: string | undefined,
  token: string,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (participantId: string) =>
      api.removeParticipant(groupId, token, participantId),
    onSuccess: () =>
      queryClient.invalidateQueries({
        queryKey: ["admin-group", groupId, token],
      }),
  });
}

export function useGroup(groupId: string | undefined, token: string) {
  return useQuery({
    queryKey: ["group", groupId, token],
    queryFn: () => api.getGroup(groupId, token),
    enabled: Boolean(groupId && token),
    refetchInterval: POLLING_REFETCH_INTERVAL,
    refetchOnWindowFocus: true,
  });
}

export function useJoinGroup(groupId: string | undefined, token: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => api.joinGroup(groupId, token, name),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["group", groupId, token] }),
  });
}

export function useAssignment(
  groupId: string | undefined,
  access: ParticipantAccess | null,
  enabled = false,
) {
  return useQuery({
    queryKey: [
      "assignment",
      groupId,
      access?.participant_id,
      access?.participant_token,
    ],
    queryFn: () =>
      api.getAssignment(
        groupId,
        access!.participant_id,
        access!.participant_token,
      ),
    enabled: enabled && Boolean(groupId && access),
  });
}
