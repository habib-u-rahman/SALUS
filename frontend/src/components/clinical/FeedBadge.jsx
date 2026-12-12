// Small label shown while Module 1's demo generator is feeding a patient,
// so staff know the readings are a simulated scenario played faster than
// real time.
// Belongs to: Module 1 Data Intake (frontend side).

const SCENARIO_NAMES = {
  ali_raza_sepsis: 'sepsis scenario',
  stable_patient: 'stable scenario',
  recovering_patient: 'recovery scenario',
  physionet_replay: 'PhysioNet replay',
}

export default function FeedBadge({ patient, long = false }) {
  const run = patient?.generator_run
  if (!run) return null
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full bg-violet-100 px-2.5 py-0.5 text-xs font-semibold text-violet-800">
      <span className="size-1.5 animate-pulse rounded-full bg-violet-600" />
      {long
        ? `Demo generator: ${SCENARIO_NAMES[run.scenario] ?? run.scenario} at ${run.speed_factor}×`
        : `demo ${run.speed_factor}×`}
    </span>
  )
}
