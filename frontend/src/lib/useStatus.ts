import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

export function useStatus() {
  return useQuery({ queryKey: ["status"], queryFn: api.status, staleTime: 60_000, retry: 1 });
}
