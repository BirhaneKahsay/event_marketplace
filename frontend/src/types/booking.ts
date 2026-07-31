export type PaymentStatus = "pending" | "paid" | "failed" | "expired";

export interface ReservationItem {
  tierId: string;
  quantity: number;
}

export interface ReservationRequest {
  eventId: string;
  items: ReservationItem[];
}

export interface ReservationResponse {
  bookingId: string;
  totalAmount: number;
  paymentStatus: PaymentStatus;
  holdExpiresInSeconds: number;
}
