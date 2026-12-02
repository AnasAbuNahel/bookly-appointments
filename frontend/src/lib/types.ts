export interface Staff {
  id: number;
  name: string;
  title: string;
  color: string;
}

export interface Service {
  id: number;
  name: string;
  description: string;
  duration_min: number;
  price: string;
  category: string;
  staff_ids: number[];
}

export interface Slot {
  start: string;
  staff_ids: number[];
}

export interface Booking {
  id?: number;
  reference: string;
  status: "confirmed" | "cancelled";
  service: { id: number; name: string; duration_min: number };
  staff: Staff;
  starts_at: string;
  ends_at: string;
  price: string;
  customer_name: string;
  customer_email?: string;
  customer_phone?: string;
  notes?: string;
  can_cancel?: boolean;
}

export interface Business {
  name: string;
  timezone: string;
  cancel_cutoff_hours: number;
  max_days_ahead: number;
}
