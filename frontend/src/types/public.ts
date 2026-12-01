export type PublicAvailabilitySlot = {
  id: number;
  label: string;
  day_of_week: number | null;
  is_available: boolean;
};

export type PublicAvailability = {
  member_name: string;
  ministry_label: string;
  team_label: string;
  updated_at: string | null;
  slots: PublicAvailabilitySlot[];
};
