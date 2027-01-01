export type Language = 'kn' | 'te' | 'ta' | 'ml';
export type Values = Record<string, string>;
export type Extracted = Record<string, { value: string; status: string; note: string }>;

export const LANGUAGES: { code: Language; name: string; native: string }[] = [
  { code: 'kn', name: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'te', name: 'Telugu', native: 'తెలుగు' },
  { code: 'ta', name: 'Tamil', native: 'தமிழ்' },
  { code: 'ml', name: 'Malayalam', native: 'മലയാളം' },
];

type Field = {
  name: string;
  label: string;
  keyboard?: 'phone-pad' | 'email-address' | 'number-pad' | 'decimal-pad';
  options?: string[];
  native: Record<Language, string>;
};

const f = (name: string, label: string, kn: string, te: string, ta: string, ml: string, extra: Partial<Field> = {}): Field =>
  ({ name, label, native: { kn, te, ta, ml }, ...extra });

// Native-language labels need review by native speakers before real use.
export const FIELDS: Field[] = [
  f('full_name', 'Full name', 'ಹೆಸರು', 'పేరు', 'பெயர்', 'പേര്'),
  f('date_of_birth', 'Date of birth (YYYY-MM-DD)', 'ಹುಟ್ಟಿದ ದಿನಾಂಕ', 'పుట్టిన తేదీ', 'பிறந்த தேதி', 'ജനന തീയതി'),
  f('gender', 'Gender', 'ಲಿಂಗ', 'లింగం', 'பாலினம்', 'ലിംഗം', { options: ['Male', 'Female', 'Other'] }),
  f('phone_number', 'Phone number', 'ಫೋನ್ ಸಂಖ್ಯೆ', 'ఫోన్ నంబర్', 'தொலைபேசி எண்', 'ഫോൺ നമ്പർ', { keyboard: 'phone-pad' }),
  f('email', 'Email', 'ಇಮೇಲ್', 'ఇమెయిల్', 'மின்னஞ்சல்', 'ഇമെയിൽ', { keyboard: 'email-address' }),
  f('address', 'Address', 'ವಿಳಾಸ', 'చిరునామా', 'முகவரி', 'വിലാസം'),
  f('city', 'City', 'ನಗರ', 'నగరం', 'நகரம்', 'നഗരം'),
  f('state', 'State', 'ರಾಜ್ಯ', 'రాష్ట్రం', 'மாநிலம்', 'സംസ്ഥാനം'),
  f('pin_code', 'PIN code', 'ಪಿನ್ ಕೋಡ್', 'పిన్ కోడ్', 'அஞ்சல் குறியீடு', 'പിൻ കോഡ്', { keyboard: 'number-pad' }),
  f('occupation', 'Occupation', 'ಉದ್ಯೋಗ', 'వృత్తి', 'தொழில்', 'തൊഴിൽ'),
  f('land_area_acres', 'Land area (acres)', 'ಜಮೀನು (ಎಕರೆ)', 'భూమి (ఎకరాలు)', 'நிலம் (ஏக்கர்)', 'ഭൂമി (ഏക്കർ)', { keyboard: 'decimal-pad' }),
  f('crop', 'Crop', 'ಬೆಳೆ', 'పంట', 'பயிர்', 'വിള'),
  f('survey_number', 'Survey number', 'ಸರ್ವೆ ಸಂಖ್ಯೆ', 'సర్వే నంబర్', 'சர்வே எண்', 'സർവേ നമ്പർ'),
];

export const CONFIRM_QUESTION: Record<Language, string> = {
  kn: 'ಈ ವಿವರಗಳು ಸರಿಯಾಗಿದೆಯೇ?', te: 'ఈ వివరాలు సరైనవేనా?', ta: 'இந்த விவரங்கள் சரியா?', ml: 'ഈ വിവരങ്ങൾ ശരിയാണോ?',
};

export const ERROR_SPOKEN: Record<Language, string> = {
  kn: 'ಏನೋ ತಪ್ಪಾಗಿದೆ. ದಯವಿಟ್ಟು ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.',
  te: 'ఏదో తప్పు జరిగింది. దయచేసి మళ్ళీ ప్రయత్నించండి.',
  ta: 'ஏதோ தவறு நடந்தது. மீண்டும் முயற்சிக்கவும்.',
  ml: 'എന്തോ കുഴപ്പം സംഭവിച്ചു. വീണ്ടും ശ്രമിക്കുക.',
};

export const emptyValues = (language: Language): Values => ({
  original_language: language,
  original_transcription: '',
  english_translation: '',
  ...Object.fromEntries(FIELDS.map((field) => [field.name, ''])),
});

/** Keeps anything the user typed, and never erases a value with an empty one. */
export function mergeExtraction(values: Values, edited: Set<string>, extracted: Extracted): Values {
  const next = { ...values };
  for (const { name } of FIELDS) {
    const value = extracted[name]?.value;
    if (value && !edited.has(name)) next[name] = value;
  }
  return next;
}

export function validate(values: Values, today = new Date()): Record<string, string> {
  const errors: Record<string, string> = {};
  const v = (name: string) => (values[name] ?? '').trim();
  if (!v('full_name')) errors.full_name = 'Full name is required.';
  const phone = v('phone_number').replace(/[\s\-().]/g, '').replace(/^(\+91|0091|91(?=\d{10}$)|0(?=\d{10}$))/, '');
  if (v('phone_number') && !/^[6-9]\d{9}$/.test(phone)) errors.phone_number = 'Enter a 10 digit mobile number.';
  if (v('pin_code') && !/^[1-9]\d{5}$/.test(v('pin_code').replace(/[\s-]/g, ''))) errors.pin_code = 'PIN code must be 6 digits.';
  if (v('email') && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v('email'))) errors.email = 'Enter a valid email address.';
  const dob = v('date_of_birth');
  if (dob) {
    const date = new Date(`${dob}T00:00:00Z`);
    const real = /^\d{4}-\d{2}-\d{2}$/.test(dob) && !Number.isNaN(date.getTime()) && date.toISOString().startsWith(dob);
    if (!real || date > today || dob < '1900-01-01') errors.date_of_birth = 'Enter a real date as YYYY-MM-DD.';
  }
  const area = v('land_area_acres');
  if (area && !(/^\d+(\.\d+)?$/.test(area) && Number(area) > 0 && Number(area) <= 100000)) {
    errors.land_area_acres = 'Enter acres, for example 2.5.';
  }
  return errors;
}

/** Labels in the chosen language, values as they will be written on the form. */
export function readBackText(values: Values, language: Language): string {
  const parts = FIELDS.filter((field) => values[field.name]?.trim())
    .map((field) => {
      // Digits are spaced so phone and PIN numbers are read one by one.
      const value = ['phone_number', 'pin_code'].includes(field.name)
        ? values[field.name].split('').join(' ') : values[field.name];
      return `${field.native[language]}: ${value}.`;
    });
  return [...parts, CONFIRM_QUESTION[language]].join(' ');
}

export const maskAadhaar = (text: string) =>
  text.replace(/(?<![\d+])[2-9]\d{3}([ -])\d{4}\1(\d{4})(?![ -]?\d)/g, 'XXXX XXXX $2');
