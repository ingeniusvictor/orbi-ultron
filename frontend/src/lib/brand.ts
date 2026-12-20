export const ASSISTANT_NAME = 'ORBI';
export const ASSISTANT_NAME_DISPLAY = 'Orbi';
export const ASSISTANT_WORDMARK = 'O·R·B·I';
export const UPSTREAM_REPO = 'github.com/codeWithNitish01/OpenUltron';

// Keep this aligned with src/ultron/brand.py. Speech recognition commonly
// turns "Orbi" into "orbit", so both forms intentionally wake the assistant.
export const WAKE_WORD = /\b(orbi|orby|orbit|orb i|or bee|órbi)\b/i;
