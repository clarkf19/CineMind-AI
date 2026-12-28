import { Movie } from "../types/movie";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

function mapApiResultToMovie(item: any): Movie {
  return {
    id: String(item.id),
    title: item.title || "",
    releaseYear: item.release_date ? String(item.release_date).split("-")[0] : "",
    posterUrl: item.poster_path || "/posters/placeholder.jpg",
    genres: item.genres ?? [],
    rating: item.vote_average ?? 0,
    recommendationScore: Math.round((item.final_score ?? 0) * 100),
    overview: item.overview || "",
    reasons: item.reasons ?? [],
    semanticScore: item.semantic_score ?? 0,
    genreScore: item.genre_score ?? 0,
    popularityScore: item.popularity_score ?? 0,
    ratingScore: item.rating_score ?? 0,
    contentScore: item.content_score ?? 0,
  };
}

async function getJson(path: string, notFoundMessage: string): Promise<any> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE}${path}`);
  } catch {
    throw new Error("Can't reach the CineMind server. Check that the backend is running, then try again.");
  }
  // 422 means the id in the URL was not a number
  if (res.status === 404 || res.status === 422) throw new Error(notFoundMessage);
  if (!res.ok) throw new Error("The CineMind server had a problem. Please try again.");
  return res.json();
}

export async function fetchMovieSearch(query: string): Promise<Movie[]> {
  const data = await getJson(`/search?q=${encodeURIComponent(query)}`, "Search is unavailable.");
  return data.results.map(mapApiResultToMovie);
}

/** Pass the search query that led to the movie to include its match scores. */
export async function fetchMovie(id: string, query?: string): Promise<Movie> {
  const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
  return mapApiResultToMovie(
    await getJson(`/movie/${encodeURIComponent(id)}${suffix}`, "Movie not found.")
  );
}
