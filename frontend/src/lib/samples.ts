import type { Lang } from "./types";

/** Sample texts. Lyrics are 19th-century public-domain libretti/poems. */
export const SAMPLES: { title: string; source: string; source_type: string; lang: Lang; text: string }[] = [
  {
    title: "Rarefied gas & voice acoustics (sample abstract)",
    source: "Sample text written for this app",
    source_type: "paper",
    lang: "en",
    text:
      "The Knudsen number is defined as Kn = λ/L, where λ is the mean free path [1]. " +
      "In rarefied gas dynamics, the Boltzmann equation is commonly solved with the Direct Simulation Monte Carlo (DSMC) method (Bird, 1994).\n\n" +
      "In voice science, the first formant frequency of the vocal tract is about 500 Hz for a neutral vowel. " +
      "Singers often look up their formant data before tuning resonances.",
  },
  {
    title: "Ständchen (Schubert D 957/4)",
    source: "Ludwig Rellstab, Schwanengesang (1828)",
    source_type: "lyrics",
    lang: "de",
    text: "Leise flehen meine Lieder\nDurch die Nacht zu dir;\nIn den stillen Hain hernieder,\nLiebchen, komm zu mir!",
  },
  {
    title: "La donna è mobile (Rigoletto)",
    source: "Francesco Maria Piave, Rigoletto (1851)",
    source_type: "lyrics",
    lang: "it",
    text: "La donna è mobile\nqual piuma al vento,\nmuta d'accento\ne di pensiero.",
  },
  {
    title: "語学日記",
    source: "サンプル文",
    source_type: "text",
    lang: "ja",
    text: "東京で新しい言語を学び始めました。毎日少しずつ練習しています。\n\n論文では平均自由行程や声道という専門用語がよく出てきます。",
  },
];
