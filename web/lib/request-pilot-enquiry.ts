import { headers } from "next/headers";
import { getPilotEnquiryHref } from "./pilot-enquiry";

export async function getRequestPilotEnquiryHref() {
  const host = (await headers()).get("host") ?? "";
  return getPilotEnquiryHref(host);
}
