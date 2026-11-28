import { describe, it, expect } from "vitest";
import { birthDataSchema } from "./profile-schema";

const base = {
  name: "A",
  date: "1990-06-15",
  time: "12:00",
  lat: 12.97,
  lng: 77.59,
  timezone: "Asia/Kolkata",
  city: "Bengaluru",
};

describe("birthDataSchema coordinates", () => {
  it("accepts valid coordinates", () => {
    expect(birthDataSchema.safeParse(base).success).toBe(true);
    expect(birthDataSchema.safeParse({ ...base, lat: -90, lng: 180 }).success).toBe(true);
  });

  it("rejects latitude outside -90..90", () => {
    expect(birthDataSchema.safeParse({ ...base, lat: 95 }).success).toBe(false);
    expect(birthDataSchema.safeParse({ ...base, lat: -91 }).success).toBe(false);
  });

  it("rejects longitude outside -180..180", () => {
    expect(birthDataSchema.safeParse({ ...base, lng: 200 }).success).toBe(false);
  });
});
