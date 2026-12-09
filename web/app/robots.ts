import type { MetadataRoute } from "next";

/**
 * What a crawler is asked to do here.
 *
 * Search engines are welcome on every page a reader can open without an
 * account. The crawlers that collect pages to train AI models, or to resell
 * them, are asked to stay out altogether: the writing here is the product.
 *
 * So are the assistants that fetch a page because somebody asked them a
 * question: the answer they give is built from the page, and the reader never
 * arrives.
 *
 * This is a request, and only a crawler that honours requests obeys it. The
 * ones that do not are stopped at the host's firewall, which is set in the
 * hosting dashboard and not in this repository.
 */
const AI_CRAWLERS = [
  "GPTBot", "OAI-SearchBot", "ClaudeBot", "anthropic-ai", "Claude-Web", "CCBot",
  "Google-Extended", "PerplexityBot", "Bytespider", "Amazonbot", "Applebot-Extended",
  "meta-externalagent", "FacebookBot", "cohere-ai", "cohere-training-data-crawler",
  "Diffbot", "ImagesiftBot", "Omgilibot", "omgili", "Timpibot", "AI2Bot", "YouBot",
  "PetalBot", "DataForSeoBot", "Scrapy",
];
const AI_ASSISTANTS = [
  "ChatGPT-User", "Claude-User", "Claude-SearchBot", "Perplexity-User", "MistralAI-User",
  "DuckAssistBot", "meta-externalfetcher", "Google-CloudVertexBot", "Gemini-Deep-Research",
  "PhindBot", "iaskspider",
];

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      // Nothing under these is a page: they are the site's own plumbing, and
      // a signed-in reader's own lists.
      { userAgent: "*", allow: "/", disallow: ["/api/", "/auth/", "/settings", "/watchlist", "/alerts"] },
      { userAgent: [...AI_CRAWLERS, ...AI_ASSISTANTS], disallow: "/" },
    ],
  };
}
