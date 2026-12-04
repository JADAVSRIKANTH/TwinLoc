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

    // Presentation-only horizontal expansion; backend coordinates stay unchanged.
    const displayX = value => Number(value) * 1.8;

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
    // Focus on one real sensor across the population. Each moth is a
    // complete WSN candidate; plotting every sensor for every moth creates
    // thousands of marks and hides the optimization relationships.
    const focusedSensor = (network?.sensor_nodes || [])[0] || null;

    const mfoCandidatePositions = focusedSensor
        ? (hasMfoAssignments
            ? mfoAssignments.map(assignment => ({
                key: `moth-${assignment.moth_index}-sensor-${focusedSensor.id}`,
                mothIndex: assignment.moth_index,
                flameIndex: assignment.flame_index,
                position: getPositionForSensor(
                    assignment.updated_position,
                    focusedSensor.id
                )
            }))
            : mfoPopulation.map((candidate, mothIndex) => ({
                key: `moth-${mothIndex}-sensor-${focusedSensor.id}`,
                mothIndex,
                position: getPositionForSensor(
                    candidate?.position,
                    focusedSensor.id
                )
            })))
        : [];

    const mfoMovementSegments = hasMfoAssignments && focusedSensor
        ? mfoAssignments.map(assignment => ({
            key: `movement-${assignment.moth_index}-sensor-${focusedSensor.id}`,
            mothIndex: assignment.moth_index,
            flameIndex: assignment.flame_index,
            from: getPositionForSensor(
                assignment.source_position,
                focusedSensor.id
            ),
            flame: getPositionForSensor(
                assignment.flame_position,
                focusedSensor.id
            ),
            to: getPositionForSensor(
                assignment.updated_position,
                focusedSensor.id
            )
        }))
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

    // Highlight one genuine assignment: the first moth assigned to the
    // current best flame (flame index 0). Other population members remain
    // visible but subdued to avoid turning the network into visual clutter.
    const highlightedAssignment = mfoAssignments.find(
        assignment => assignment.flame_index === 0
    );

    const highlightedRelationship = highlightedAssignment && focusedSensor
        ? [{
            key: `best-flame-link-${focusedSensor.id}`,
            source: getPositionForSensor(
                highlightedAssignment.source_position,
                focusedSensor.id
            ),
            flame: getPositionForSensor(
                highlightedAssignment.flame_position,
                focusedSensor.id
            ),
            updated: getPositionForSensor(
                highlightedAssignment.updated_position,
                focusedSensor.id
            )
        }]
        : [];

    // Hybrid MFO-GA traces expose three real stages: evaluation,
    // MFO exploration, and GA exploitation. Detect this trace separately
    // so its phase-specific metadata is not mistaken for standalone MFO or GA.
    const isHybridTrace = Array.isArray(trace) && trace.some(snapshot =>
        snapshot?.phase === "mfo_exploration" ||
        snapshot?.phase === "ga_exploitation"
    );

    const hybridPreviousSnapshot = snapshotsToShow.length > 1
        ? snapshotsToShow[snapshotsToShow.length - 2]
        : null;
    const hybridCurrentPopulation = isHybridTrace && Array.isArray(currentSnapshot?.population)
        ? currentSnapshot.population
        : [];
    const hybridPreviousPopulation = isHybridTrace && Array.isArray(hybridPreviousSnapshot?.population)
        ? hybridPreviousSnapshot.population
        : [];
    const hybridCurrentCandidates = focusedSensor
        ? hybridCurrentPopulation.map((candidate, candidateIndex) => ({
            key: `hybrid-current-${candidateIndex}-sensor-${focusedSensor.id}`,
            position: getPositionForSensor(candidate?.position, focusedSensor.id)
        }))
        : [];
    const hybridPreviousCandidates = focusedSensor
        ? hybridPreviousPopulation.map((candidate, candidateIndex) => ({
            key: `hybrid-previous-${candidateIndex}-sensor-${focusedSensor.id}`,
            position: getPositionForSensor(candidate?.position, focusedSensor.id)
        }))
        : [];
    const hybridDetails = currentSnapshot?.details || {};
    const hybridPhaseLabel = currentSnapshot?.phase === "mfo_exploration"
        ? "MFO exploration · Spiral position update"
        : currentSnapshot?.phase === "ga_exploitation"
            ? "GA exploitation · Selection, crossover and mutation"
            : currentSnapshot?.phase === "final_evaluation"
                ? "Final offspring evaluation"
                : "Population evaluation";

    // Standalone GA traces use their own reproduction phase and operation schema.
    const isGaTrace = !isMfoTrace && !isHybridTrace && Array.isArray(trace) && trace.some(snapshot =>
        snapshot?.phase === "reproduction" &&
        typeof snapshot?.operation === "string" &&
        snapshot.operation.toLowerCase().includes("crossover")
    );

    const previousSnapshot = snapshotsToShow.length > 1
        ? snapshotsToShow[snapshotsToShow.length - 2]
        : null;

    const gaPreviousPopulation = isGaTrace &&
        currentSnapshot?.phase === "reproduction" &&
        Array.isArray(previousSnapshot?.population)
        ? previousSnapshot.population
        : [];

    const gaCurrentPopulation = isGaTrace && Array.isArray(currentSnapshot?.population)
        ? currentSnapshot.population
        : [];

    const gaCandidatePositions = focusedSensor
        ? gaCurrentPopulation.map((candidate, candidateIndex) => ({
            key: `ga-current-${candidateIndex}-sensor-${focusedSensor.id}`,
            candidateIndex,
            position: getPositionForSensor(candidate?.position, focusedSensor.id),
            fitness: candidate?.fitness
        }))
        : [];

    const gaPreviousCandidatePositions = focusedSensor
        ? gaPreviousPopulation.map((candidate, candidateIndex) => ({
            key: `ga-previous-${candidateIndex}-sensor-${focusedSensor.id}`,
            candidateIndex,
            position: getPositionForSensor(candidate?.position, focusedSensor.id)
        }))
        : [];

    const gaDetails = currentSnapshot?.details || {};
    const gaPhaseLabel = currentSnapshot?.phase === "reproduction"
        ? "Selection → Crossover → Mutation"
        : "Population evaluation";

    return (
        <div className="visualizer-card">
            <h2>Physical Network</h2>

            <svg
                width="100%"
                height="580"
                viewBox={`0 0 ${(network?.network_width || 100) * 1.8} ${network?.network_height || 100}`}
                preserveAspectRatio="xMidYMid meet"
            >
                <defs>
                    <filter id="mfo-flame-glow" x="-200%" y="-200%" width="400%" height="400%">
                        <feGaussianBlur stdDeviation="0.65" result="blur" />
                        <feMerge>
                            <feMergeNode in="blur" />
                            <feMergeNode in="SourceGraphic" />
                        </feMerge>
                    </filter>
                    <filter id="mfo-selected-moth-glow" x="-300%" y="-300%" width="600%" height="600%">
                        <feGaussianBlur stdDeviation="0.9" result="blur" />
                        <feMerge>
                            <feMergeNode in="blur" />
                            <feMergeNode in="SourceGraphic" />
                        </feMerge>
                    </filter>
                </defs>

                {/* Communication Range */}
                {network?.anchor_nodes?.map(anchor => (
                    <circle
                        key={`range-${anchor.id}`}
                        cx={displayX(anchor.x)}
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
                        .map(position => `${displayX(position.x)},${position.y}`)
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

                {/* Focused relationship for the moth assigned to the best flame.
                    Lines connect recorded source, flame target, and updated endpoint. */}
                {isMfoTrace && highlightedRelationship.map(link => {
                    if (!validPosition(link.source) || !validPosition(link.flame) ||
                        !validPosition(link.updated)) return null;

                    return (
                        <g key={link.key} opacity="0.9">
                            <line
                                x1={displayX(link.source.x)}
                                y1={link.source.y}
                                x2={displayX(link.flame.x)}
                                y2={link.flame.y}
                                stroke="#38bdf8"
                                strokeWidth="0.28"
                                strokeDasharray="0.8 0.45"
                            />
                            <line
                                x1={displayX(link.flame.x)}
                                y1={link.flame.y}
                                x2={displayX(link.updated.x)}
                                y2={link.updated.y}
                                stroke="#fb923c"
                                strokeWidth="0.38"
                            />
                        </g>
                    );
                })}

                {/* Focus moth glyph: a visual marker for the actual moth assigned
                    to flame 0. Its endpoint is the backend-recorded updated position. */}
                {isMfoTrace && highlightedRelationship.map(link => {
                    if (!validPosition(link.updated)) return null;

                    return (
                        <g
                            key={`focused-moth-${link.key}`}
                            transform={`translate(${displayX(link.updated.x)} ${link.updated.y})`}
                            style={{
                                transition: "transform 650ms cubic-bezier(0.22, 1, 0.36, 1)",
                                pointerEvents: "none"
                            }}
                        >
                            <circle
                                cx="0"
                                cy="0"
                                r="2.35"
                                fill="none"
                                stroke="#fbbf24"
                                strokeWidth="0.28"
                                opacity="0.95"
                                filter="url(#mfo-selected-moth-glow)"
                            />
                            <circle
                                cx="0"
                                cy="0"
                                r="1.65"
                                fill="rgba(251,191,36,0.12)"
                                stroke="#fde68a"
                                strokeWidth="0.16"
                            />
                            <ellipse
                                cx="-0.8"
                                cy="-0.65"
                                rx="1.05"
                                ry="0.62"
                                fill="#fbbf24"
                                stroke="#78350f"
                                strokeWidth="0.16"
                                transform="rotate(-28 -0.8 -0.65)"
                            />
                            <ellipse
                                cx="0.8"
                                cy="-0.65"
                                rx="1.05"
                                ry="0.62"
                                fill="#fbbf24"
                                stroke="#78350f"
                                strokeWidth="0.16"
                                transform="rotate(28 0.8 -0.65)"
                            />
                            <ellipse
                                cx="0"
                                cy="0"
                                rx="0.38"
                                ry="1.15"
                                fill="#f97316"
                                stroke="#7c2d12"
                                strokeWidth="0.18"
                            />
                            <circle cx="0" cy="-1.15" r="0.38" fill="#fde68a" stroke="#7c2d12" strokeWidth="0.15" />
                        </g>
                    );
                })}

                {/* MFO-specific population and movement layer.
                    These marks use only positions recorded in the backend trace. */}
                {isMfoTrace && mfoMovementSegments.map(segment => {
                    if (!validPosition(segment.from) || !validPosition(segment.to)) {
                        return null;
                    }

                    return (
                        <g key={segment.key} opacity={segment.flameIndex === 0 ? "0.9" : "0.22"}>
                            <line
                                x1={displayX(segment.from.x)}
                                y1={segment.from.y}
                                x2={displayX(segment.flame?.x ?? segment.to.x)}
                                y2={segment.flame?.y ?? segment.to.y}
                                stroke="#38bdf8"
                                strokeWidth={segment.flameIndex === 0 ? "0.42" : "0.18"}
                                strokeDasharray="0.8 0.55"
                            />
                            <line
                                x1={displayX(segment.flame?.x ?? segment.from.x)}
                                y1={segment.flame?.y ?? segment.from.y}
                                x2={displayX(segment.to.x)}
                                y2={segment.to.y}
                                stroke="#f59e0b"
                                strokeWidth={segment.flameIndex === 0 ? "0.5" : "0.2"}
                                style={{
                                    transition: "x2 520ms cubic-bezier(0.22, 1, 0.36, 1), y2 520ms cubic-bezier(0.22, 1, 0.36, 1)"
                                }}
                            />
                        </g>
                    );
                })}

                {isMfoTrace && mfoCandidatePositions.map(candidate => {
                    if (!validPosition(candidate.position)) return null;

                    return (
                        <circle
                            key={candidate.key}
                            cx={displayX(candidate.position.x)}
                            cy={candidate.position.y}
                            r={candidate.flameIndex === 0 ? "1.02" : "0.62"}
                            fill={candidate.flameIndex === 0 ? "#fbbf24" : "#f59e0b"}
                            stroke={candidate.flameIndex === 0 ? "#fff7cc" : "none"}
                            strokeWidth={candidate.flameIndex === 0 ? "0.22" : "0"}
                            opacity={candidate.flameIndex === 0 ? "1" : "0.28"}
                            filter={candidate.flameIndex === 0 ? "url(#mfo-selected-moth-glow)" : undefined}
                            style={{
                                transition: "cx 520ms cubic-bezier(0.22, 1, 0.36, 1), cy 520ms cubic-bezier(0.22, 1, 0.36, 1)"
                            }}
                        />
                    );
                })}

                {isMfoTrace && focusedSensor && uniqueMfoFlames.map(([flameIndex, flamePosition]) => {
                    const position = getPositionForSensor(
                        flamePosition,
                        focusedSensor.id
                    );

                    if (!validPosition(position)) return null;

                    const markerSize = flameIndex === 0 ? 1.35 : 0.9;

                    return (
                        <polygon
                            key={`flame-${flameIndex}-sensor-${focusedSensor.id}`}
                            points={[
                                `${displayX(position.x)},${position.y - markerSize}`,
                                `${displayX(position.x + markerSize)},${position.y}`,
                                `${displayX(position.x)},${position.y + markerSize}`,
                                `${displayX(position.x - markerSize)},${position.y}`
                            ].join(" ")}
                            fill="#c026d3"
                            stroke="#ffffff"
                            strokeWidth="0.22"
                            opacity={flameIndex === 0 ? "1" : "0.58"}
                            filter={flameIndex === 0 ? "url(#mfo-flame-glow)" : undefined}
                        />
                    );
                })}

                {/* GA population layer. Candidate coordinates are taken from
                    the recorded generation snapshots. No parent-child links are
                    drawn because the backend trace does not identify those pairs. */}
                {isGaTrace && currentSnapshot?.phase === "reproduction" &&
                    gaPreviousCandidatePositions.map(candidate => {
                        if (!validPosition(candidate.position)) return null;

                        return (
                            <circle
                                key={candidate.key}
                                cx={displayX(candidate.position.x)}
                                cy={candidate.position.y}
                                r="0.72"
                                fill="#94a3b8"
                                stroke="#e2e8f0"
                                strokeWidth="0.12"
                                opacity="0.28"
                            />
                        );
                    })}

                {isGaTrace && gaCandidatePositions.map(candidate => {
                    if (!validPosition(candidate.position)) return null;

                    return (
                        <circle
                            key={candidate.key}
                            cx={displayX(candidate.position.x)}
                            cy={candidate.position.y}
                            r="0.95"
                            fill="#06b6d4"
                            stroke="#cffafe"
                            strokeWidth="0.16"
                            opacity="0.82"
                            style={{
                                transition: "cx 520ms cubic-bezier(0.22, 1, 0.36, 1), cy 520ms cubic-bezier(0.22, 1, 0.36, 1)"
                            }}
                        />
                    );
                })}

                {/* Hybrid MFO-GA population layer. These are actual candidate
                    coordinates from evaluation, MFO exploration, and GA offspring
                    snapshots. No unrecorded flame or parent-child links are drawn. */}
                {isHybridTrace && currentSnapshot?.phase !== "evaluation" &&
                    hybridPreviousCandidates.map(candidate => {
                        if (!validPosition(candidate.position)) return null;
                        return (
                            <circle
                                key={candidate.key}
                                cx={displayX(candidate.position.x)}
                                cy={candidate.position.y}
                                r="0.72"
                                fill="#94a3b8"
                                stroke="#e2e8f0"
                                strokeWidth="0.12"
                                opacity="0.3"
                            />
                        );
                    })}

                {isHybridTrace && hybridCurrentCandidates.map(candidate => {
                    if (!validPosition(candidate.position)) return null;
                    return (
                        <circle
                            key={candidate.key}
                            cx={displayX(candidate.position.x)}
                            cy={candidate.position.y}
                            r="0.95"
                            fill={currentSnapshot?.phase === "ga_exploitation" ? "#f59e0b" : "#06b6d4"}
                            stroke={currentSnapshot?.phase === "ga_exploitation" ? "#ffedd5" : "#cffafe"}
                            strokeWidth="0.16"
                            opacity="0.84"
                            style={{
                                transition: "cx 520ms cubic-bezier(0.22, 1, 0.36, 1), cy 520ms cubic-bezier(0.22, 1, 0.36, 1)"
                            }}
                        />
                    );
                })}

                {/* Actual sensor positions */}
                {network?.sensor_nodes?.map(sensor => (
                    <circle
                        key={`sensor-${sensor.id}`}
                        cx={displayX(sensor.x)}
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
                            cx={displayX(estimated.x)}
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
                        cx={displayX(anchor.x)}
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
                        ● Moth candidates (focused sensor)
                    </span>
                    <span style={{ color: "#fbbf24" }}>
                        ✦ Highlighted moth
                    </span>
                    {hasMfoAssignments && (
                        <span style={{ color: "#38bdf8" }}>
                            ┄ Best-flame assignment
                        </span>
                    )}
                    {currentSnapshot?.phase === "spiral_update" && (
                        <span style={{ color: "#d97706" }}>
                            ─ Source-to-updated movement
                        </span>
                    )}
                    {hasMfoAssignments && (
                        <span style={{ color: "#c026d3" }}>
                            ◆ Flame positions (focused sensor)
                        </span>
                    )}
                </div>
            )}

            {isMfoTrace && focusedSensor && (
                <p
                    style={{
                        marginTop: "6px",
                        marginBottom: "0",
                        fontSize: "0.78rem",
                        color: "#cbd5e1",
                        textAlign: "center"
                    }}
                >
                    Focused view: Sensor {focusedSensor.id} across the moth population
                    {" · "}Showing {mfoCandidatePositions.length} candidate positions
                    {hasMfoAssignments ? " and their assigned flame relationships" : ""}
                </p>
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
                    {highlightedAssignment
                        ? ` · Highlight: moth ${highlightedAssignment.moth_index} → flame ${highlightedAssignment.flame_index}`
                        : ""}
                </p>
            )}

            {isMfoTrace && (
                <p
                    style={{
                        marginTop: "6px",
                        marginBottom: "0",
                        fontSize: "0.76rem",
                        color: "#94a3b8",
                        textAlign: "center"
                    }}
                >
                    Smooth motion interpolates between recorded source and updated coordinates.
                    It is a visual transition, not an additional path calculated by the MFO solver.
                </p>
            )}

            {isHybridTrace && (
                <>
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
                        {currentSnapshot?.phase !== "evaluation" && (
                            <span style={{ color: "#94a3b8" }}>
                                ● Previous stage population
                            </span>
                        )}
                        <span style={{ color: currentSnapshot?.phase === "ga_exploitation" ? "#f59e0b" : "#06b6d4" }}>
                            ● {currentSnapshot?.phase === "ga_exploitation"
                                ? "Current offspring (fitness pending)"
                                : "Current hybrid population"}
                        </span>
                    </div>

                    <p
                        style={{
                            marginTop: "7px",
                            marginBottom: "0",
                            fontSize: "0.78rem",
                            color: "#cbd5e1",
                            textAlign: "center"
                        }}
                    >
                        Focused view: Sensor {focusedSensor?.id ?? "—"} across
                        {" "}{hybridCurrentCandidates.length} current candidate positions
                        {currentSnapshot?.phase !== "evaluation"
                            ? ` · ${hybridPreviousCandidates.length} previous-stage positions`
                            : ""}
                    </p>

                    <p
                        style={{
                            marginTop: "8px",
                            marginBottom: "0",
                            fontSize: "0.8rem",
                            color: "#94a3b8",
                            textAlign: "center"
                        }}
                    >
                        Hybrid MFO-GA · Iteration {currentSnapshot?.iteration ?? "—"}
                        {" · "}{hybridPhaseLabel}
                        {" · "}Population {currentSnapshot?.population_size ?? hybridCurrentPopulation.length}
                        {currentSnapshot?.phase === "ga_exploitation"
                            ? " · Fitness pending next evaluation"
                            : ""}
                        {currentSnapshot?.phase === "mfo_exploration" && hybridDetails.flame_count !== undefined
                            ? ` · Flames ${hybridDetails.flame_count}`
                            : ""}
                        {currentSnapshot?.phase === "mfo_exploration" && hybridDetails.adaptive_parameter_a !== undefined
                            ? ` · a = ${Number(hybridDetails.adaptive_parameter_a).toFixed(3)}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.parent_pairs !== undefined
                            ? ` · Parent pairs ${hybridDetails.parent_pairs}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.crossover_attempts !== undefined
                            ? ` · Crossover attempts ${hybridDetails.crossover_attempts}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.successful_crossovers !== undefined
                            ? ` · Successful crossovers ${hybridDetails.successful_crossovers}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.mutation_calls !== undefined
                            ? ` · Mutation calls ${hybridDetails.mutation_calls}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.mutated_sensor_coordinates !== undefined
                            ? ` · Mutated sensor coordinates ${hybridDetails.mutated_sensor_coordinates}`
                            : ""}
                        {currentSnapshot?.phase === "ga_exploitation" && hybridDetails.elitism
                            ? ` · ${hybridDetails.elite_individuals ?? 1} elite retained`
                            : ""}
                    </p>

                    <p
                        style={{
                            marginTop: "6px",
                            marginBottom: "0",
                            fontSize: "0.76rem",
                            color: "#94a3b8",
                            textAlign: "center"
                        }}
                    >
                        MFO and GA stages use backend-recorded candidate positions and operation metadata.
                        Individual flame assignments and parent-child crossover links are not present in this trace.
                    </p>
                </>
            )}

            {isGaTrace && (
                <>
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
                        {currentSnapshot?.phase === "reproduction" && (
                            <span style={{ color: "#94a3b8" }}>
                                ● Previous evaluated population
                            </span>
                        )}
                        <span style={{ color: "#06b6d4" }}>
                            ● Current GA population
                        </span>
                    </div>

                    <p
                        style={{
                            marginTop: "7px",
                            marginBottom: "0",
                            fontSize: "0.78rem",
                            color: "#cbd5e1",
                            textAlign: "center"
                        }}
                    >
                        Focused view: Sensor {focusedSensor?.id ?? "—"} across
                        {" "}{gaCandidatePositions.length} current candidate positions
                        {currentSnapshot?.phase === "reproduction"
                            ? ` · ${gaPreviousCandidatePositions.length} previous-generation positions`
                            : ""}
                    </p>

                    <p
                        style={{
                            marginTop: "8px",
                            marginBottom: "0",
                            fontSize: "0.8rem",
                            color: "#94a3b8",
                            textAlign: "center"
                        }}
                    >
                        GA · Iteration {currentSnapshot?.iteration ?? "—"} · {gaPhaseLabel}
                        {" · "}Population {currentSnapshot?.population_size ?? gaCurrentPopulation.length}
                        {gaDetails.selection_operations !== undefined
                            ? ` · Selections ${gaDetails.selection_operations}`
                            : ""}
                        {gaDetails.crossover_operations !== undefined
                            ? ` · Crossovers ${gaDetails.crossover_operations}`
                            : ""}
                        {gaDetails.mutated_sensor_coordinates !== undefined
                            ? ` · Mutated coordinates ${gaDetails.mutated_sensor_coordinates}`
                            : ""}
                        {gaDetails.elitism
                            ? " · Elitism retained"
                            : ""}
                    </p>

                    <p
                        style={{
                            marginTop: "6px",
                            marginBottom: "0",
                            fontSize: "0.76rem",
                            color: "#94a3b8",
                            textAlign: "center"
                        }}
                    >
                        The trace records generation positions and operation counts,
                        but not individual parent-child mappings; no crossover paths are inferred.
                    </p>
                </>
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
