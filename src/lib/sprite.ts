export const FRAME_WIDTH = 192;
export const FRAME_HEIGHT = 208;

const LOOK_FRAME_COUNT = 16;

const SUPPORTED_SPRITE_VERSIONS = [1, 2, 3] as const;

export type SpriteVersionNumber = (typeof SUPPORTED_SPRITE_VERSIONS)[number];

interface AnimationStateBase {
  readonly id: string;
  readonly label: string;
  readonly frames: number;
  readonly frameDurationsMs: readonly number[];
}

interface RowAnimationState extends AnimationStateBase {
  readonly layout: 'row';
  readonly row: number;
  readonly startColumn: number;
}

interface GridAnimationState extends AnimationStateBase {
  readonly layout: 'grid';
  readonly startRow: number;
  readonly columns: number;
}

type AnimationStateDefinition = RowAnimationState | GridAnimationState;
type NonEmptyAnimationStateDefinitions = readonly [
  AnimationStateDefinition,
  ...AnimationStateDefinition[],
];

function rowAnimation<
  const Id extends string,
  const Durations extends readonly number[],
>(
  id: Id,
  label: string,
  row: number,
  frameDurationsMs: Durations,
  startColumn = 0,
) {
  return {
    id,
    label,
    layout: 'row' as const,
    row,
    startColumn,
    frames: frameDurationsMs.length,
    frameDurationsMs,
  };
}

const STANDARD_ANIMATION_STATES = [
  rowAnimation('idle', 'Idle', 0, [280, 110, 110, 140, 140, 320]),
  rowAnimation(
    'running-right',
    'Run right',
    1,
    [120, 120, 120, 120, 120, 120, 120, 220],
  ),
  rowAnimation(
    'running-left',
    'Run left',
    2,
    [120, 120, 120, 120, 120, 120, 120, 220],
  ),
  rowAnimation('waving', 'Waving', 3, [140, 140, 140, 280]),
  rowAnimation('jumping', 'Jumping', 4, [140, 140, 140, 140, 280]),
  rowAnimation('failed', 'Failed', 5, [140, 140, 140, 140, 140, 140, 140, 240]),
  rowAnimation('waiting', 'Waiting', 6, [150, 150, 150, 150, 150, 260]),
  rowAnimation('running', 'Working', 7, [120, 120, 120, 120, 120, 220]),
  rowAnimation('review', 'Review', 8, [150, 150, 150, 150, 150, 280]),
] as const satisfies NonEmptyAnimationStateDefinitions;

const LOOK_AROUND = {
  id: 'look',
  label: 'Look 360°',
  layout: 'grid',
  startRow: 9,
  columns: 8,
  frames: LOOK_FRAME_COUNT,
  frameDurationsMs: Array.from({ length: LOOK_FRAME_COUNT }, () => 160),
} as const satisfies GridAnimationState;

const V2_ANIMATION_STATES = [
  ...STANDARD_ANIMATION_STATES,
  LOOK_AROUND,
] as const satisfies NonEmptyAnimationStateDefinitions;

// Desktop hatch-pet's preview_pet.py specifies the four-frame V3 timings.
const RUN_TIMING = [120, 120, 120, 120] as const;
const V3_ANIMATION_STATES = [
  rowAnimation('idle', 'Idle', 0, [2010, 990, 1260, 2340]),
  rowAnimation('waving', 'Waving', 3, [140, 140, 140, 280]),
  rowAnimation('jumping', 'Jumping', 4, [175, 175, 175, 315]),
  rowAnimation('failed', 'Failed', 5, [280, 280, 280, 380]),
  rowAnimation('waiting', 'Waiting', 6, [225, 225, 225, 335]),
  rowAnimation('running', 'Working', 7, [180, 180, 180, 280]),
  rowAnimation('review', 'Review', 8, [225, 225, 225, 355]),
  LOOK_AROUND,
  rowAnimation('up-left', 'Run up-left', 14, RUN_TIMING),
  rowAnimation('up', 'Run up', 11, RUN_TIMING),
  rowAnimation('up-right', 'Run up-right', 13, RUN_TIMING),
  rowAnimation('running-left', 'Run left', 2, RUN_TIMING),
  rowAnimation('neutral', 'Look forward', 0, [Infinity], 6),
  rowAnimation('running-right', 'Run right', 1, RUN_TIMING),
  rowAnimation('down-left', 'Run down-left', 16, RUN_TIMING),
  rowAnimation('down', 'Run down', 12, RUN_TIMING),
  rowAnimation('down-right', 'Run down-right', 15, RUN_TIMING),
] as const satisfies NonEmptyAnimationStateDefinitions;

export type AnimationState =
  | (typeof V2_ANIMATION_STATES)[number]
  | (typeof V3_ANIMATION_STATES)[number];
export type AnimationStateId = AnimationState['id'];
export type NonEmptyAnimationStates = readonly [AnimationState, ...AnimationState[]];

export interface AtlasSpec {
  readonly columns: number;
  readonly rows: number;
  readonly width: number;
  readonly height: number;
}

interface SpriteFormat {
  readonly version: SpriteVersionNumber;
  readonly atlas: AtlasSpec;
  readonly animationStates: NonEmptyAnimationStates;
}

const SPRITE_FORMATS = {
  1: {
    version: 1,
    atlas: {
      columns: 8,
      rows: 9,
      width: FRAME_WIDTH * 8,
      height: FRAME_HEIGHT * 9,
    },
    animationStates: STANDARD_ANIMATION_STATES,
  },
  2: {
    version: 2,
    atlas: {
      columns: 8,
      rows: 11,
      width: FRAME_WIDTH * 8,
      height: FRAME_HEIGHT * 11,
    },
    animationStates: V2_ANIMATION_STATES,
  },
  3: {
    version: 3,
    atlas: {
      columns: 8,
      rows: 17,
      width: FRAME_WIDTH * 8,
      height: FRAME_HEIGHT * 17,
    },
    animationStates: V3_ANIMATION_STATES,
  },
} as const satisfies Record<SpriteVersionNumber, SpriteFormat>;

export interface FrameSource {
  readonly column: number;
  readonly row: number;
}

export interface ImageDimensions {
  readonly width: number;
  readonly height: number;
}

export function isSpriteVersionNumber(value: unknown): value is SpriteVersionNumber {
  return SUPPORTED_SPRITE_VERSIONS.some((version) => version === value);
}

export function getAnimationStates(version: SpriteVersionNumber): NonEmptyAnimationStates {
  return SPRITE_FORMATS[version].animationStates;
}

export function getDefaultAnimationState(version: SpriteVersionNumber): AnimationState {
  return getAnimationStates(version)[0];
}

export function getAnimationState(
  version: SpriteVersionNumber,
  stateId: string,
): AnimationState | undefined {
  return getAnimationStates(version).find((state) => state.id === stateId);
}

function assertFrameInRange(state: AnimationState, frame: number): void {
  if (!Number.isInteger(frame) || frame < 0 || frame >= state.frames) {
    throw new RangeError(`Frame ${String(frame)} is outside the ${state.id} animation.`);
  }
}

export function getFrameSource(state: AnimationState, frame: number): FrameSource {
  assertFrameInRange(state, frame);

  if (state.layout === 'row') {
    return { column: state.startColumn + frame, row: state.row };
  }

  return {
    column: frame % state.columns,
    row: state.startRow + Math.floor(frame / state.columns),
  };
}

export function getFrameDurationMs(state: AnimationState, frame: number): number {
  assertFrameInRange(state, frame);

  const duration = state.frameDurationsMs[frame];
  if (duration === undefined) {
    throw new Error(`The ${state.id} animation is missing a duration for frame ${String(frame)}.`);
  }

  return duration;
}

export function getExpectedAtlas(version: SpriteVersionNumber): AtlasSpec {
  return SPRITE_FORMATS[version].atlas;
}

export function assertAtlasDimensions(
  actual: ImageDimensions,
  version: SpriteVersionNumber,
): AtlasSpec {
  const expected = getExpectedAtlas(version);
  if (actual.width === expected.width && actual.height === expected.height) {
    return expected;
  }

  const detectedVersion = SUPPORTED_SPRITE_VERSIONS.find((candidate) => {
    const candidateAtlas = getExpectedAtlas(candidate);
    return candidateAtlas.width === actual.width && candidateAtlas.height === actual.height;
  });

  if (detectedVersion !== undefined) {
    throw new Error(
      `This is a v${String(detectedVersion)} atlas. Set “spriteVersionNumber” to `
        + `${String(detectedVersion)} in pet.json or choose the matching v${String(version)} image.`,
    );
  }

  throw new Error(
    `The sprite sheet is ${String(actual.width)} × ${String(actual.height)}; `
      + `v${String(version)} requires ${String(expected.width)} × ${String(expected.height)}.`,
  );
}
