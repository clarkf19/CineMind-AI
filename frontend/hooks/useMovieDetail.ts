"use client";

import { useState, useEffect } from "react";
import { fetchMovie } from "../lib/api";
import { Movie } from "../types/movie";

export const useMovieDetail = (movieId: string, query?: string) => {
  const [movie, setMovie] = useState<Movie | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let isCurrent = true;
    setIsLoading(true);
    setError(null);

    fetchMovie(movieId, query)
      .then((result) => isCurrent && setMovie(result))
      .catch((err: Error) => isCurrent && setError(err.message))
      .finally(() => isCurrent && setIsLoading(false));

    return () => {
      isCurrent = false;
    };
  }, [movieId, query]);

  return { movie, isLoading, error };
};
