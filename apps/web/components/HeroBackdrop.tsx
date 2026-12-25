"use client";

import { useEffect, useRef } from "react";

/**
 * Theme-aware hero background video.
 *
 * Two 720p loops (dark: cyan filaments on black, light: teal ink on near-white)
 * are present in the DOM but only the active theme's video is ever loaded and
 * played. Reduced-motion users, small screens and Save-Data visitors get the
 * poster only. Off-screen and hidden tabs pause playback.
 */
export function HeroBackdrop() {
  const containerRef = useRef<HTMLDivElement>(null);
  const darkVideoRef = useRef<HTMLVideoElement>(null);
  const lightVideoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const container = containerRef.current;
    const darkVideo = darkVideoRef.current;
    const lightVideo = lightVideoRef.current;
    if (!container || !darkVideo || !lightVideo) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const smallScreen = window.matchMedia("(max-width: 767px)");
    const connection = (
      navigator as Navigator & { connection?: { saveData?: boolean } }
    ).connection;
    let inView = true;

    const activeVideo = () =>
      document.documentElement.classList.contains("dark") ? darkVideo : lightVideo;
    const inactiveVideo = () =>
      activeVideo() === darkVideo ? lightVideo : darkVideo;

    const update = () => {
      const active = activeVideo();
      const inactive = inactiveVideo();
      inactive.pause();
      const shouldPlay =
        !reducedMotion.matches &&
        !smallScreen.matches &&
        !connection?.saveData &&
        inView &&
        !document.hidden;
      if (!shouldPlay) {
        active.pause();
        return;
      }
      active.muted = true;
      if (active.readyState === 0) active.load();
      void active.play().catch(() => {});
    };

    const intersection = new IntersectionObserver(
      (entries) => {
        inView = entries[0]?.isIntersecting ?? true;
        update();
      },
      { threshold: 0.05 },
    );
    intersection.observe(container);

    const themeObserver = new MutationObserver(update);
    themeObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["class"],
    });

    const onVisibility = () => update();
    document.addEventListener("visibilitychange", onVisibility);
    reducedMotion.addEventListener("change", update);
    smallScreen.addEventListener("change", update);

    update();

    return () => {
      intersection.disconnect();
      themeObserver.disconnect();
      document.removeEventListener("visibilitychange", onVisibility);
      reducedMotion.removeEventListener("change", update);
      smallScreen.removeEventListener("change", update);
      darkVideo.pause();
      lightVideo.pause();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 select-none overflow-hidden"
    >
      {/* Light theme: teal ink on near-white */}
      <video
        ref={lightVideoRef}
        className="hero-backdrop-media absolute inset-0 h-full w-full object-cover object-center opacity-80 dark:hidden"
        poster="/hero-bg-light-poster.webp"
        muted
        loop
        playsInline
        preload="none"
        tabIndex={-1}
        disablePictureInPicture
      >
        <source src="/hero-bg-light.mp4" type="video/mp4" />
      </video>

      {/* Dark theme: cyan filaments on near-black */}
      <video
        ref={darkVideoRef}
        className="hero-backdrop-media absolute inset-0 hidden h-full w-full object-cover object-center opacity-90 dark:block"
        poster="/hero-bg-dark-poster.webp"
        muted
        loop
        playsInline
        preload="none"
        tabIndex={-1}
        disablePictureInPicture
      >
        <source src="/hero-bg-dark.mp4" type="video/mp4" />
      </video>

      {/* Light-theme readability scrim behind the headline + bottom fade */}
      <div className="absolute inset-0 dark:hidden">
        <div className="absolute inset-0 bg-[#f7fbfc]/55" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_62%_42%_at_50%_34%,rgba(247,251,252,0.96),rgba(247,251,252,0.72)_55%,rgba(247,251,252,0.25)_100%)]" />
        <div className="absolute inset-x-0 bottom-0 h-40 bg-gradient-to-b from-transparent to-[#f7fbfc]" />
      </div>

      {/* Dark-theme readability scrim behind the headline + bottom fade */}
      <div className="absolute inset-0 hidden dark:block">
        <div className="absolute inset-0 bg-[#09090b]/55" />
        <div className="absolute inset-0 bg-[radial-gradient(ellipse_62%_42%_at_50%_32%,rgba(9,9,11,0.92),rgba(9,9,11,0.62)_55%,rgba(9,9,11,0.18)_100%)]" />
        <div className="absolute inset-x-0 bottom-0 h-40 bg-gradient-to-b from-transparent to-[#09090b]" />
      </div>
    </div>
  );
}
