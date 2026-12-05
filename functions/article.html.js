import { renderDetailPage } from "./_render.js";

export function onRequest(context) {
  return renderDetailPage(context, "article");
}
