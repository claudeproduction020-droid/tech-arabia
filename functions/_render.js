const SITE = "https://tech-arabia-3gd.pages.dev";

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[char]);
}

function safeJson(value) {
  return JSON.stringify(value).replace(/</g, "\\u003c").replace(/>/g, "\\u003e").replace(/&/g, "\\u0026");
}

function setMeta(html, attribute, name, content) {
  const escapedName = name.replace(/[.*+?^$()|[\]\\]/g, "\\$&");
  const pattern = new RegExp("<meta\\b(?=[^>]*\\b" + attribute + "=[\"']" + escapedName + "[\"'])[^>]*>", "i");
  const tag = '<meta ' + attribute + '="' + escapeHtml(name) + '" content="' + escapeHtml(content) + '">';
  if (pattern.test(html)) return html.replace(pattern, tag);
  return html.replace("</head>", tag + "\n</head>");
}

function setCanonical(html, url) {
  const pattern = /<link\b(?=[^>]*\brel=["']canonical["'])[^>]*>/i;
  const tag = '<link rel="canonical" href="' + escapeHtml(url) + '">';
  return pattern.test(html) ? html.replace(pattern, tag) : html.replace("</head>", tag + "\n</head>");
}

function setTitle(html, title) {
  const safe = escapeHtml(title);
  return /<title>[\s\S]*?<\/title>/i.test(html)
    ? html.replace(/<title>[\s\S]*?<\/title>/i, "<title>" + safe + "</title>")
    : html.replace("</head>", "<title>" + safe + "</title>\n</head>");
}

function paragraphs(value) {
  return String(value ?? "").trim().split(/\n\s*\n/).map((part) => part.trim()).filter(Boolean)
    .map((part) => "<p>" + escapeHtml(part).replace(/\n/g, "<br>") + "</p>").join("");
}

function injectSchema(html, schema) {
  const script = '<script type="application/ld+json">' + safeJson(schema) + "</script>";
  return html.replace("</head>", script + "\n</head>");
}

function metadata(html, { title, description, canonical, image, imageAlt, schema, type }) {
  html = setTitle(html, title);
  html = setCanonical(html, canonical);
  html = setMeta(html, "name", "description", description);
  html = setMeta(html, "name", "robots", "index,follow,max-image-preview:large");
  html = setMeta(html, "name", "twitter:card", "summary_large_image");
  html = setMeta(html, "name", "twitter:title", title);
  html = setMeta(html, "name", "twitter:description", description);
  html = setMeta(html, "name", "twitter:image", image);
  html = setMeta(html, "name", "twitter:image:alt", imageAlt);
  html = setMeta(html, "property", "og:type", type || "article");
  html = setMeta(html, "property", "og:locale", "ar_AR");
  html = setMeta(html, "property", "og:site_name", "تكنولوجيا");
  html = setMeta(html, "property", "og:title", title);
  html = setMeta(html, "property", "og:description", description);
  html = setMeta(html, "property", "og:url", canonical);
  html = setMeta(html, "property", "og:image", image);
  html = setMeta(html, "property", "og:image:alt", imageAlt);
  return injectSchema(html, schema);
}

function renderNews(html, item, canonical) {
  const title = item.title || "خبر تقني";
  const description = String(item.summary || title).replace(/\s+/g, " ").trim().slice(0, 300);
  const image = item.imageUrl && /^https:\/\//i.test(item.imageUrl)
    ? item.imageUrl : SITE + "/assets/hero-ai.jpg";
  const imageAlt = item.imageAlt || title;
  const publisher = {
    "@type": "Organization",
    name: "تكنولوجيا",
    logo: { "@type": "ImageObject", url: SITE + "/favicon.svg" }
  };
  const schema = {
    "@context": "https://schema.org",
    "@type": "NewsArticle",
    headline: title,
    description,
    datePublished: item.publishedAt || undefined,
    inLanguage: "ar",
    articleSection: item.category || "تقنية",
    author: publisher,
    publisher,
    mainEntityOfPage: { "@type": "WebPage", "@id": canonical },
    url: canonical,
    isAccessibleForFree: true,
    image: image !== SITE + "/assets/hero-ai.jpg" ? [image] : undefined
  };
  const date = item.publishedAt ? new Date(item.publishedAt) : null;
  const dateText = date && !Number.isNaN(date.getTime())
    ? new Intl.DateTimeFormat("ar", { dateStyle: "full", timeZone: "UTC" }).format(date)
    : "تاريخ غير متاح";
  let story = '<div class="category">' + escapeHtml(item.category || "تقنية") + '</div>' +
    "<h1>" + escapeHtml(title) + '</h1><time class="meta" datetime="' + escapeHtml(item.publishedAt || "") + '">' +
    escapeHtml(dateText) + "</time>";
  if (item.imageUrl && /^https:\/\//i.test(item.imageUrl)) {
    story += '<figure class="hero-figure"><img class="hero-image" src="' + escapeHtml(item.imageUrl) +
      '" alt="' + escapeHtml(imageAlt) + '" loading="eager" decoding="async">';
    if (item.imageCredit) story += '<figcaption class="hero-caption">الصورة: ' + escapeHtml(item.imageCredit) + "</figcaption>";
    story += "</figure>";
  }
  story += '<p class="summary">' + escapeHtml(item.summary || "") + "</p>";
  if (item.content) story += '<div class="content">' + paragraphs(item.content) + "</div>";
  story += '<div class="sourcebox"><strong>المصدر الأصلي: ' + escapeHtml(item.sourceName || "غير محدد") + "</strong>";
  if (item.sourceUrl && /^https:\/\//i.test(item.sourceUrl)) {
    story += '<br><a href="' + escapeHtml(item.sourceUrl) + '" target="_blank" rel="noopener noreferrer">فتح المصدر الأصلي</a>';
  }
  story += "</div>";
  html = html.replace(/(<article\b[^>]*\bid=["']story["'][^>]*>)[\s\S]*?(<\/article>)/i, (match, opening, closing) => opening + story + closing);
  return metadata(html, { title: title + " | تكنولوجيا", description, canonical, image, imageAlt, schema, type: "article" });
}

function renderArticle(html, item, canonical) {
  const title = item.title || "مقال تقني";
  const description = String(item.excerpt || title).replace(/\s+/g, " ").trim().slice(0, 300);
  const image = SITE + "/assets/hero-ai.jpg";
  const imageAlt = "تكنولوجيا — " + title;
  const body = String(item.content || "");
  const schema = {
    "@context": "https://schema.org",
    "@type": "TechArticle",
    headline: title,
    description,
    inLanguage: "ar",
    articleSection: item.category || "تقنية",
    author: { "@type": "Organization", name: "تكنولوجيا" },
    publisher: {
      "@type": "Organization",
      name: "تكنولوجيا",
      logo: { "@type": "ImageObject", url: SITE + "/favicon.svg" }
    },
    mainEntityOfPage: { "@type": "WebPage", "@id": canonical },
    url: canonical,
    isAccessibleForFree: true,
    articleBody: body.slice(0, 5000),
    wordCount: body.trim().split(/\s+/).filter(Boolean).length
  };
  const article = '<div class="category">' + escapeHtml(item.category || "تقنية") + "</div>" +
    "<h1>" + escapeHtml(title) + '</h1><div class="date">' + escapeHtml(item.date || "") + "</div>" +
    '<p class="excerpt">' + escapeHtml(item.excerpt || "") + '</p><div class="content">' +
    paragraphs(body) + '</div><p class="note">هذا محتوى توعوي عام. الأخبار العاجلة والمعلومات المتغيرة تحتاج إلى مصادر وتواريخ تحقق واضحة.</p>';
  html = html.replace(/(<article\b[^>]*\bid=["']article["'][^>]*>)[\s\S]*?(<\/article>)/i, (match, opening, closing) => opening + article + closing);
  return metadata(html, { title: title + " | تكنولوجيا", description, canonical, image, imageAlt, schema, type: "article" });
}

export async function renderDetailPage(context, kind) {
  const request = context.request;
  if (request.method !== "GET" && request.method !== "HEAD") {
    return new Response("Method Not Allowed", { status: 405, headers: { Allow: "GET, HEAD" } });
  }
  const url = new URL(request.url);
  const id = url.searchParams.get("id");
  const templatePath = kind === "news" ? "/news-article.html" : "/article.html";
  const dataPath = kind === "news" ? "/news.json" : "/articles.json";
  const fallback = () => context.env.ASSETS.fetch(new URL(templatePath, url.origin));
  if (!id) return fallback();

  try {
    const [templateResponse, dataResponse] = await Promise.all([
      fallback(),
      context.env.ASSETS.fetch(new URL(dataPath, url.origin))
    ]);
    if (!templateResponse.ok || !dataResponse.ok) return fallback();
    const [template, records] = await Promise.all([templateResponse.text(), dataResponse.json()]);
    const item = Array.isArray(records) ? records.find((record) =>
      record && record.id === id && (kind !== "news" || record.published === true)
    ) : null;
    if (!item) return new Response(template, {
      status: 404,
      headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" }
    });

    const canonical = SITE + templatePath + "?id=" + encodeURIComponent(id);
    const html = kind === "news"
      ? renderNews(template, item, canonical)
      : renderArticle(template, item, canonical);
    const headers = new Headers(templateResponse.headers);
    headers.set("Content-Type", "text/html; charset=utf-8");
    headers.set("Cache-Control", "public, max-age=0, s-maxage=300, stale-while-revalidate=3600");
    headers.set("X-Robots-Tag", "index, follow, max-image-preview:large");
    return new Response(request.method === "HEAD" ? null : html, { status: 200, headers });
  } catch (error) {
    return fallback();
  }
}
