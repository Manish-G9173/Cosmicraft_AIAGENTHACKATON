import { useCallback, useEffect, useRef, useState, type CSSProperties } from "react";

type Language = "en" | "hi";
type RevealPosition = { x: number; y: number };

const captions = {
  en: {
    title: "Move over the field to see crop damage (illustration)",
    healthy: "Healthy",
    damaged: "Damaged",
    slider: "Move the slider to reveal crop damage",
    illustration: "Illustration",
  },
  hi: {
    title: "फसल की क्षति देखने के लिए खेत पर जाएँ (चित्रण)",
    healthy: "स्वस्थ",
    damaged: "क्षतिग्रस्त",
    slider: "फसल की क्षति देखने के लिए स्लाइडर चलाएँ",
    illustration: "चित्रण",
  },
} as const;

const revealMask =
  "radial-gradient(circle 120px at var(--reveal-x) var(--reveal-y), transparent 0 76px, black 120px)";

export function CropFieldReveal({ language }: { language: Language }) {
  const fieldRef = useRef<HTMLDivElement | null>(null);
  const [revealPosition, setRevealPosition] = useState<RevealPosition | null>(null);
  const [sliderValue, setSliderValue] = useState(50);
  const text = captions[language];

  const updateReveal = useCallback((clientX: number, clientY: number) => {
    const field = fieldRef.current;
    if (!field) return;
    const bounds = field.getBoundingClientRect();
    const x = Math.min(Math.max(clientX - bounds.left, 0), bounds.width);
    const y = Math.min(Math.max(clientY - bounds.top, 0), bounds.height);
    setRevealPosition({ x, y });
    setSliderValue(Math.round((x / bounds.width) * 100));
  }, []);

  useEffect(() => {
    const field = fieldRef.current;
    if (!field) return;

    const updateFromTouch = (event: TouchEvent) => {
      const touch = event.touches[0];
      if (touch) updateReveal(touch.clientX, touch.clientY);
    };

    field.addEventListener("touchstart", updateFromTouch, { passive: true });
    field.addEventListener("touchmove", updateFromTouch, { passive: true });
    return () => {
      field.removeEventListener("touchstart", updateFromTouch);
      field.removeEventListener("touchmove", updateFromTouch);
    };
  }, [updateReveal]);

  const setSliderReveal = (value: number) => {
    setSliderValue(value);
    const field = fieldRef.current;
    if (!field) return;
    const bounds = field.getBoundingClientRect();
    setRevealPosition({ x: (bounds.width * value) / 100, y: bounds.height / 2 });
  };

  const maskStyle = revealPosition
    ? ({
        "--reveal-x": `${revealPosition.x}px`,
        "--reveal-y": `${revealPosition.y}px`,
        maskImage: revealMask,
        WebkitMaskImage: revealMask,
      } as CSSProperties)
    : undefined;

  return (
    <section className="border-b border-emerald-950/10 bg-[#f2f7ef] py-14 sm:py-16">
      <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
        <h2 className="mb-6 text-center text-xl font-extrabold tracking-tight text-brand-950 sm:text-2xl">
          {text.title}
        </h2>
        <div
          ref={fieldRef}
          className="relative aspect-video touch-pan-y overflow-hidden rounded-2xl border border-emerald-950/15 bg-emerald-950 shadow-xl shadow-emerald-950/15"
          role="img"
          aria-label={
            language === "hi"
              ? "स्वस्थ खेत और जलभराव से प्रभावित फसल का चित्रण"
              : "Illustration of a healthy field and a flooded, damaged crop"
          }
        >
          <img
            src="/illustrations/flooded-field.svg"
            alt=""
            aria-hidden="true"
            draggable={false}
            className="absolute inset-0 h-full w-full select-none object-cover"
          />
          <img
            src="/illustrations/healthy-field.svg"
            alt=""
            aria-hidden="true"
            draggable={false}
            onPointerMove={(event) => {
              if (event.pointerType === "mouse" || event.pointerType === "pen") {
                updateReveal(event.clientX, event.clientY);
              }
            }}
            onPointerLeave={(event) => {
              if (event.pointerType === "mouse" || event.pointerType === "pen") {
                setRevealPosition(null);
              }
            }}
            style={maskStyle}
            className="absolute inset-0 h-full w-full select-none object-cover"
          />
          <span className="pointer-events-none absolute bottom-3 right-3 rounded-full border border-white/40 bg-emerald-950/65 px-3 py-1 text-[10px] font-bold uppercase tracking-wider text-white backdrop-blur-sm">
            {text.illustration}
          </span>
        </div>
        <div className="mx-auto mt-4 flex max-w-2xl items-center gap-3 text-xs font-semibold text-slate-700 sm:gap-4">
          <span>{text.healthy}</span>
          <input
            type="range"
            min="0"
            max="100"
            value={sliderValue}
            aria-label={text.slider}
            onChange={(event) => setSliderReveal(Number(event.currentTarget.value))}
            className="h-2 min-w-0 flex-1 cursor-pointer accent-emerald-800"
          />
          <span>{text.damaged}</span>
        </div>
      </div>
    </section>
  );
}
