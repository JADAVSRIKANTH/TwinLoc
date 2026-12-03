function PhysicalNetwork({
    network,
    trace = [],
    currentSnapshotIndex = 0
}) {
    const snapshotsToShow = Array.isArray(trace)
        ? trace.slice(0, currentSnapshotIndex + 1)
        : [];

    const getSensorPosition = (snapshot, sensorId) => {
        const positions = snapshot?.best_position;

        return (
            positions?.[sensorId] ??
            positions?.[Number(sensorId)] ??
            null
        );
    };

    const sensorTrajectories = (network?.sensor_nodes || []).map(sensor => {
        const points = snapshotsToShow
            .map(snapshot => getSensorPosition(snapshot, sensor.id))
            .filter(position =>
                position &&
                Number.isFinite(position.x) &&
                Number.isFinite(position.y)
            );

        return {
            sensorId: sensor.id,
            points
        };
    });

    const currentSnapshot = snapshotsToShow[snapshotsToShow.length - 1];

    // Identify an MFO trace from its backend-specific metadata anywhere
    // in the supplied trace, so the first evaluation step is visualized too.
    const isMfoTrace = Array.isArray(trace) && trace.some(snapshot =>
        Array.isArray(snapshot?.details?.moth_flame_assignments)
    );

    const mfoAssignments =
        currentSnapshot?.details?.moth_flame_assignments || [];

    const hasMfoAssignments = mfoAssignments.length > 0;
    const mfoPopulation = Array.isArray(currentSnapshot?.population)
        ? currentSnapshot.population
        : [];

    const getPositionForSensor = (positionMap, sensorId) => (
        positionMap?.[sensorId] ??
        positionMap?.[Number(sensorId)] ??
        null
    );

    const validPosition = position => (
        position &&
        Number.isFinite(position.x) &&
        Number.isFinite(position.y)
    );

    // On evaluation snapshots, population candidates are read directly
    // from the evaluated population. On spiral-update snapshots, the
    // updated candidates and their source-to-result movements come from
    // the per-moth metadata recorded by the backend.
    const mfoCandidatePositions = hasMfoAssignments
        ? mfoAssignments.flatMap(assignment =>
            (network?.sensor_nodes || []).map(sensor => ({
                key: `moth-${assignment.moth_index}-sensor-${sensor.id}`,
                position: getPositionForSensor(
                    assignment.updated_position,
                    sensor.id
                )
            }))
        )
        : mfoPopulation.flatMap((candidate, mothIndex) =>
            (network?.sensor_nodes || []).map(sensor => ({
                key: `moth-${mothIndex}-sensor-${sensor.id}`,
                position: getPositionForSensor(
                    candidate?.position,
                    sensor.id
                )
            }))
        );

    const mfoMovementSegments = hasMfoAssignments
        ? mfoAssignments.flatMap(assignment =>
            (network?.sensor_nodes || []).map(sensor => {
                const from = getPositionForSensor(
                    assignment.source_position,
                    sensor.id
                );
                const to = getPositionForSensor(
                    assignment.updated_position,
                    sensor.id
                );

                return {
                    key: `movement-${assignment.moth_index}-sensor-${sensor.id}`,
                    from,
                    to
                };
            })
        )
        : [];

    // Multiple moths can share a flame as the flame count decreases.
    // Render each actual flame once rather than duplicating its markers.
    const uniqueMfoFlames = hasMfoAssignments
        ? Array.from(
            new Map(
                mfoAssignments.map(assignment => [
                    assignment.flame_index,
                    assignment.flame_position
                ])
            ).entries()
        )
        : [];

    const mfoPhaseLabel = currentSnapshot?.phase === "spiral_update"
        ? "Spiral update"
        : "Population evaluation";

    return (
        <div className="visualizer-card">
            <h2>Physical Network</h2>

            <svg
                width="100%"
                height="420"
                viewBox={`0 0 ${network?.network_width || 100} ${network?.network_height || 100}`}
                preserveAspectRatio="xMidYMid meet"
            >
                {/* Communication Range */}
                {network?.anchor_nodes?.map(anchor => (
                    <circle
                        key={`range-${anchor.id}`}
                        cx={anchor.x}
                        cy={anchor.y}
                        r={network.communication_range}
                        fill="rgba(59,130,246,0.08)"
                        stroke="none"
                    />
                ))}

                {/* Recorded best-position trajectories up to the current snapshot */}
                {sensorTrajectories.map(trajectory => {
                    if (trajectory.points.length < 2) return null;

                    const points = trajectory.points
                        .map(position => `${position.x},${position.y}`)
                        .join(" ");

                    return (
                        <polyline
                            key={`trajectory-${trajectory.sensorId}`}
                            points={points}
                            fill="none"
                            stroke="#16a34a"
                            strokeWidth="0.35"
                            strokeDasharray="1.1 0.7"
                            opacity="0.65"
                        />
                    );
                })}

                {/* MFO-specific population and movement layer.
                    These marks use only positions recorded in the backend trace. */}
                {isMfoTrace && mfoMovementSegments.map(segment => {
                    if (!validPosition(segment.from) || !validPosition(segment.to)) {
                        return null;
                    }

                    return (
                        <line
                            key={segment.key}
                            x1={segment.from.x}
                            y1={segment.from.y}
                            x2={segment.to.x}
                            y2={segment.to.y}
                            stroke="#f59e0b"
                            strokeWidth="0.16"
                            opacity="0.24"
                        />
                    );
                })}

                {isMfoTrace && mfoCandidatePositions.map(candidate => {
                    if (!validPosition(candidate.position)) return null;

                    return (
                        <circle
                            key={candidate.key}
                            cx={candidate.position.x}
                            cy={candidate.position.y}
                            r="0.72"
                            fill="#f59e0b"
                            opacity="0.42"
                        />
                    );
                })}

                {isMfoTrace && uniqueMfoFlames.flatMap(([flameIndex, flamePosition]) =>
                    (network?.sensor_nodes || []).map(sensor => {
                        const position = getPositionForSensor(
                            flamePosition,
                            sensor.id
                        );

                        if (!validPosition(position)) return null;

                        const markerSize = 0.95;

                        return (
                            <polygon
                                key={`flame-${flameIndex}-sensor-${sensor.id}`}
                                points={[
                                    `${position.x},${position.y - markerSize}`,
                                    `${position.x + markerSize},${position.y}`,
                                    `${position.x},${position.y + markerSize}`,
                                    `${position.x - markerSize},${position.y}`
                                ].join(" ")}
                                fill="#c026d3"
                                stroke="#ffffff"
                                strokeWidth="0.22"
                                opacity="0.82"
                            />
                        );
                    })
                )}

                {/* Actual sensor positions */}
                {network?.sensor_nodes?.map(sensor => (
                    <circle
                        key={`sensor-${sensor.id}`}
                        cx={sensor.x}
                        cy={sensor.y}
                        r="1.8"
                        fill="#9ca3af"
                    />
                ))}

                {/* Current estimated sensor positions from the backend snapshot */}
                {network?.sensor_nodes?.map(sensor => {
                    const estimated = getSensorPosition(
                        currentSnapshot,
                        sensor.id
                    );

                    if (
                        !estimated ||
                        !Number.isFinite(estimated.x) ||
                        !Number.isFinite(estimated.y)
                    ) {
                        return null;
                    }

                    return (
                        <circle
                            key={`estimated-${sensor.id}`}
                            cx={estimated.x}
                            cy={estimated.y}
                            r="1.8"
                            fill="#16a34a"
                            stroke="#ffffff"
                            strokeWidth="0.45"
                        />
                    );
                })}

                {/* Anchor Nodes */}
                {network?.anchor_nodes?.map(anchor => (
                    <circle
                        key={`anchor-${anchor.id}`}
                        cx={anchor.x}
                        cy={anchor.y}
                        r="2"
                        fill="#2563eb"
                    />
                ))}
            </svg>

            {isMfoTrace && (
                <div
                    style={{
                        display: "flex",
                        gap: "14px",
                        flexWrap: "wrap",
                        justifyContent: "center",
                        alignItems: "center",
                        marginTop: "10px",
                        fontSize: "0.82rem",
                        color: "#cbd5e1"
                    }}
                >
                    <span style={{ color: "#f59e0b" }}>
                        ● Moth candidates / updated positions
                    </span>
                    {currentSnapshot?.phase === "spiral_update" && (
                        <span style={{ color: "#d97706" }}>
                            ─ Source-to-updated movement
                        </span>
                    )}
                    {hasMfoAssignments && (
                        <span style={{ color: "#c026d3" }}>
                            ◆ Flame positions
                        </span>
                    )}
                </div>
            )}

            {isMfoTrace && (
                <p
                    style={{
                        marginTop: "8px",
                        marginBottom: "0",
                        fontSize: "0.8rem",
                        color: "#94a3b8",
                        textAlign: "center"
                    }}
                >
                    MFO · Iteration {currentSnapshot?.iteration ?? "—"} · {mfoPhaseLabel}
                    {" · "}Population {currentSnapshot?.population_size ?? mfoPopulation.length}
                    {" · "}Flames {currentSnapshot?.flame_count ?? currentSnapshot?.details?.flame_count ?? "—"}
                    {currentSnapshot?.details?.adaptive_parameter !== undefined
                        ? ` · a = ${Number(currentSnapshot.details.adaptive_parameter).toFixed(3)}`
                        : ""}
                </p>
            )}

            <div
                style={{
                    display: "flex",
                    gap: "18px",
                    flexWrap: "wrap",
                    justifyContent: "center",
                    marginTop: "12px"
                }}
            >
                <span style={{ color: "#9ca3af" }}>
                    ● Actual Sensor Positions
                </span>
                <span style={{ color: "#16a34a" }}>
                    ● Current Best Estimates / Recorded Trajectories
                </span>
                <span style={{ color: "#2563eb" }}>
                    ● Anchor Nodes
                </span>
            </div>

            <p
                style={{
                    marginTop: "10px",
                    fontSize: "0.85rem",
                    color: "#94a3b8",
                    textAlign: "center"
                }}
            >
                Estimates and trajectories are drawn only from backend snapshots
                up to the currently selected playback step.
            </p>
        </div>
    );
}

export default PhysicalNetwork;
