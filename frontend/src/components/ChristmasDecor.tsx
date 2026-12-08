import { useEffect, useRef, useState } from "react";

const LIGHT_COUNT = 9;

export default function ChristmasDecor() {
  const [isGiftOpen, setIsGiftOpen] = useState(false);
  const [breakingLights, setBreakingLights] = useState<Set<number>>(
    () => new Set(),
  );
  const [litLights, setLitLights] = useState<Set<number>>(
    () => new Set(Array.from({ length: LIGHT_COUNT }, (_, index) => index)),
  );
  const [rideKey, setRideKey] = useState(0);
  const [snowVariant, setSnowVariant] = useState(0);
  const [showSanta, setShowSanta] = useState(false);
  const completedOffCycle = useRef(false);
  const [grinchKey, setGrinchKey] = useState(0);

  useEffect(() => {
    if (!showSanta) return undefined;

    // Keep the decorative ride ephemeral even if animationend is not emitted
    // by a browser after a reduced-motion or tab-visibility change.
    const cleanupTimer = window.setTimeout(() => setShowSanta(false), 5600);
    return () => window.clearTimeout(cleanupTimer);
  }, [rideKey, showSanta]);

  function toggleLight(index: number) {
    const previousSize = litLights.size;
    const next = new Set(litLights);
    const wasLit = next.has(index);
    if (wasLit) {
      next.delete(index);
      setBreakingLights((current) => new Set(current).add(index));
      window.setTimeout(() => {
        setBreakingLights((current) => {
          const remaining = new Set(current);
          remaining.delete(index);
          return remaining;
        });
      }, 520);
    } else next.add(index);

    const reachedAllOff = next.size === 0 && previousSize !== 0;
    const completedFullCycle =
      next.size === LIGHT_COUNT &&
      previousSize !== LIGHT_COUNT &&
      completedOffCycle.current;

    if (reachedAllOff) {
      completedOffCycle.current = true;
      setGrinchKey((key) => key + 1);
      setShowSanta(false);
    } else if (completedFullCycle) {
      completedOffCycle.current = false;
      setRideKey((key) => key + 1);
      setSnowVariant(Math.floor(Math.random() * 4));
      setShowSanta(true);
    } else if (next.size !== LIGHT_COUNT) {
      // Santa can only appear after the complete all-off -> all-on sequence.
      setShowSanta(false);
    }

    setLitLights(next);
  }

  return (
    <>
      <div className="light-strand">
        {Array.from({ length: LIGHT_COUNT }, (_, index) => (
          <button
            key={index}
            type="button"
            aria-label={`${litLights.has(index) ? "Turn off" : "Turn on"} Christmas light ${index + 1}`}
            aria-pressed={litLights.has(index)}
            className={`light${litLights.has(index) ? " is-lit" : ""}${breakingLights.has(index) ? " is-breaking" : ""}`}
            onClick={() => toggleLight(index)}
          >
            <span className="light-cracks" aria-hidden="true" />
          </button>
        ))}
      </div>
      <div className="sky-decoration" aria-hidden="true">
        <span className="aurora aurora-one" />
        <span className="aurora aurora-two" />
        <span className="aurora aurora-three" />
      </div>
      {litLights.size === LIGHT_COUNT && showSanta && (
        <>
          <div className="santa-moon" aria-hidden="true" />
          <div className="santa-nightfall" aria-hidden="true" />
          <div
            className={`santa-ride snow-variant-${snowVariant}`}
            key={rideKey}
            aria-hidden="true"
            onAnimationEnd={(event) => {
              if (event.animationName === "santa-across") {
                setShowSanta(false);
              }
            }}
          >
            <div className="santa-rider-motion">
              <img
                className="santa-rider"
                src={`${import.meta.env.BASE_URL}assets/santa-renindeer-clean.png`}
                alt="Santa"
              />
            </div>
            <span className="snow-shower">
              {Array.from({ length: 8 }, (_, index) => (
                <span className="falling-snow" key={index}>
                  ❄
                </span>
              ))}
            </span>
          </div>
        </>
      )}
      {litLights.size === 0 && (
        <div className="grinch-event" key={grinchKey} aria-hidden="true">
          <div className="grinch-dim" />
          <img
            className="grinch-peek"
            src={`${import.meta.env.BASE_URL}assets/grinch.png`}
            alt="The grinch"
          />
        </div>
      )}
      <div className="snowfall" aria-hidden="true">
        {Array.from({ length: 12 }, (_, index) => (
          <span className="snowflake" key={index}>
            ❄
          </span>
        ))}
      </div>
      <button
        className={`gift-decoration${isGiftOpen ? " is-open" : ""}`}
        type="button"
        aria-label={isGiftOpen ? "Close festive gift" : "Open festive gift"}
        aria-pressed={isGiftOpen}
        onClick={() => setIsGiftOpen((open) => !open)}
      >
        <span className="gift-lid" />
        <span className="gift-box" />
        <span className="gift-ribbon gift-ribbon-vertical" />
        <span className="gift-ribbon gift-ribbon-horizontal" />
        <span className="gift-bow gift-bow-left" />
        <span className="gift-bow gift-bow-right" />
        {isGiftOpen && (
          <span className="confetti" aria-hidden="true">
            {Array.from({ length: 14 }, (_, index) => (
              <span className="confetti-piece" key={index} />
            ))}
          </span>
        )}
      </button>
    </>
  );
}
