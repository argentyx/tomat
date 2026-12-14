// Single source of truth for Pomodoro durations, shared by the signed-in
// timer (server-backed) and the public /timer page (client-only).
export const MODES = {
  focus: {
    label: 'Фокус',
    short: 'Фокус',
    minutes: 25,
    seconds: 25 * 60,
  },
  short_break: {
    label: 'Короткий перерыв',
    short: 'Перерыв',
    minutes: 5,
    seconds: 5 * 60,
  },
  long_break: {
    label: 'Длинный перерыв',
    short: 'Отдых',
    minutes: 15,
    seconds: 15 * 60,
  },
}

export const MODE_KEYS = ['focus', 'short_break', 'long_break']

export function modeIsBreak(mode) {
  return mode === 'short_break' || mode === 'long_break'
}

export function secondsFor(mode) {
  return MODES[mode]?.seconds ?? MODES.focus.seconds
}
