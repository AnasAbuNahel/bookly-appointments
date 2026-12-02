import { useQuery } from "@tanstack/react-query";
import { api } from "./api";
import type { Business, Service, Staff } from "./types";

export const useBusiness = () => useQuery({ queryKey: ["business"], queryFn: () => api<Business>("/business"), staleTime: Infinity });
export const useCatalog = () => useQuery({ queryKey: ["catalog"], queryFn: () => api<{ services: Service[]; staff: Staff[] }>("/services") });
