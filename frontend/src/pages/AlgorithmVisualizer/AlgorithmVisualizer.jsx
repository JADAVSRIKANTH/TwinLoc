import { useState, useEffect, useRef } from "react";

import ControlPanel from "./ControlPanel";
import PhysicalNetwork from "./PhysicalNetwork";
import Sidebar from "../../components/Sidebar/Sidebar";
import { useNetwork } from "../../context/NetworkContext";

import "./AlgorithmVisualizer.css";

import {
    ResponsiveContainer,
    LineChart,
    Line,
    XAxis,
    YAxis,
    CartesianGrid,
    Tooltip
} from "recharts";


const API_URL = "http://127.0.0.1:8000";


function calculateSnapshotRMSE(trueSensors, estimatedPositions) {

    if (!trueSensors || !estimatedPositions) return null;

    let totalSquaredError = 0;
    let matchedNodes = 0;

    trueSensors.forEach(sensor => {

        const estimated = estimatedPositions[sensor.id];

        if (!estimated) return;

        const dx = sensor.x - estimated.x;
        const dy = sensor.y - estimated.y;

        totalSquaredError += dx * dx + dy * dy;

        matchedNodes++;
    });

    if (matchedNodes === 0) return null;

    return Math.sqrt(totalSquaredError / matchedNodes);
}


function AlgorithmVisualizer() {

    const { network } = useNetwork();


    // ==========================================
    // Control States
    // ==========================================

    const [algorithm, setAlgorithm] =
        useState("hybrid_mfo_ga");

    const [speed, setSpeed] =
        useState("Normal");

    const [running, setRunning] =
        useState(false);

    const [iteration, setIteration] =
        useState(0);

    const [maxIterations, setMaxIterations] =
        useState(100);


    // ==========================================
    // Backend Trace States
    // ==========================================

    const [trace, setTrace] =
        useState([]);

    const [currentSnapshotIndex, setCurrentSnapshotIndex] =
        useState(0);

    const [simulationNetwork, setSimulationNetwork] =
        useState(network);

    const [loading, setLoading] =
        useState(false);

    const [error, setError] =
        useState("");

    const [executionTime, setExecutionTime] =
        useState(null);

    // Final backend result, including any post-optimization refinement
    const [finalLocalizationResult, setFinalLocalizationResult] =
        useState(null);

    const [finalAnalytics, setFinalAnalytics] =
        useState(null);

    // ==========================================
    // Sensor-Level Analysis State
    // ==========================================

    const [selectedSensorId, setSelectedSensorId] =
        useState("");

    // Tracks the active trace request so results from an older network
    // cannot be applied after the user generates a different network.
    const activeTraceRequestRef = useRef(null);

    // Keep the latest network available to async request callbacks.
    const networkRef = useRef(network);
    networkRef.current = network;


    // ==========================================
    // Initialize Network
    // ==========================================

    useEffect(() => {

        // Invalidate any request that was started for the previous network.
        if (activeTraceRequestRef.current) {
            activeTraceRequestRef.current.abort();
            activeTraceRequestRef.current = null;
        }

        setRunning(false);
        setLoading(false);
        setSimulationNetwork(network || null);

        // A trace and its metrics belong to the network that produced them.
        // Clear them whenever the generated network changes.
        setTrace([]);
        setCurrentSnapshotIndex(0);
        setIteration(0);
        setMaxIterations(100);
        setExecutionTime(null);
        setFinalLocalizationResult(null);
        setFinalAnalytics(null);
        setError("");

    }, [network]);


    // Keep a valid sensor selected whenever the network changes
    useEffect(() => {

        const sensors = simulationNetwork?.sensor_nodes || [];

        if (sensors.length === 0) {
            setSelectedSensorId("");
            return;
        }

        const selectionExists = sensors.some(
            sensor => String(sensor.id) === String(selectedSensorId)
        );

        if (!selectionExists) {
            setSelectedSensorId(String(sensors[0].id));
        }

    }, [simulationNetwork, selectedSensorId]);


    // ==========================================
    // Current Snapshot
    // ==========================================

    const currentSnapshot = trace.length > 0
        ? trace[currentSnapshotIndex]
        : null;


    // ==========================================
    // Estimated Sensor Positions
    // ==========================================

    const estimatedSensors = (() => {

        if (!simulationNetwork?.sensor_nodes) return [];

        if (!currentSnapshot?.best_position) {
            return simulationNetwork.sensor_nodes;
        }

        return simulationNetwork.sensor_nodes.map(sensor => {

            const estimated =
                currentSnapshot.best_position[sensor.id];

            if (!estimated) return sensor;

            return {
                ...sensor,
                x: estimated.x,
                y: estimated.y
            };

        });

    })();


    // ==========================================
    // Actual Optimization Population
    // ==========================================

    const populationIndividuals = Array.isArray(
        currentSnapshot?.population
    )
        ? currentSnapshot.population
        : [];

    const candidateSensorCount = populationIndividuals.reduce(
        (total, individual) => {
            return total + Object.keys(individual.position || {}).length;
        },
        0
    );


    // ==========================================
    // Selected Sensor Candidate Analysis
    // ==========================================

    const selectedSensor = simulationNetwork?.sensor_nodes?.find(
        sensor => String(sensor.id) === String(selectedSensorId)
    ) || null;

    const selectedSensorCandidates = populationIndividuals
        .map((individual, individualIndex) => {
            const position =
                individual.position?.[selectedSensorId] ??
                individual.position?.[Number(selectedSensorId)];

            if (
                !position ||
                !Number.isFinite(position.x) ||
                !Number.isFinite(position.y)
            ) {
                return null;
            }

            return {
                id: individualIndex,
                x: position.x,
                y: position.y,
                fitness: individual.fitness
            };
        })
        .filter(Boolean);

    const selectedSensorBestPosition =
        currentSnapshot?.best_position?.[selectedSensorId] ??
        currentSnapshot?.best_position?.[Number(selectedSensorId)] ??
        null;

    // Best-position history for this sensor, taken from actual backend snapshots
    const selectedSensorTrajectory = trace
        .map(snapshot => {
            const position =
                snapshot.best_position?.[selectedSensorId] ??
                snapshot.best_position?.[Number(selectedSensorId)];

            if (
                !position ||
                !Number.isFinite(position.x) ||
                !Number.isFinite(position.y)
            ) {
                return null;
            }

            return {
                iteration: snapshot.iteration,
                x: position.x,
                y: position.y
            };
        })
        .filter(Boolean);

    const networkWidth =
        simulationNetwork?.network_width || 100;

    const networkHeight =
        simulationNetwork?.network_height || 100;

    // Presentation-only horizontal expansion for the population plot.
    const displayPopulationX = value => Number(value) * 1.8;

    const trajectoryPoints = selectedSensorTrajectory
        .map(point => `${point.x},${point.y}`)
        .join(" ");


    // ==========================================
    // Actual Metrics
    // ==========================================

    // Intermediate optimizer fitness and final backend evaluation are distinct.
    const traceFitness = currentSnapshot?.best_fitness ?? null;

    const finalFitness =
        finalLocalizationResult?.best_fitness ??
        finalLocalizationResult?.post_refinement_fitness ??
        null;

    const preRefinementFitness =
        finalLocalizationResult?.pre_refinement_fitness ?? null;

    const postRefinementFitness =
        finalLocalizationResult?.post_refinement_fitness ??
        finalLocalizationResult?.best_fitness ??
        null;

    const finalRMSE =
        finalAnalytics?.rmse ??
        finalLocalizationResult?.rmse ??
        null;

    const finalMLE =
        finalAnalytics?.mean_localization_error ??
        finalLocalizationResult?.mean_localization_error ??
        null;

    const coverageRate =
        finalAnalytics?.localization_coverage_rate ??
        finalAnalytics?.localization_coverage ??
        null;

    const successRate =
        finalAnalytics?.localization_success_rate ??
        finalAnalytics?.localization_success ??
        null;

    const localizedNodes =
        finalAnalytics?.localized_nodes ??
        finalLocalizationResult?.localized_nodes ??
        null;

    const totalNodes =
        finalAnalytics?.total_nodes ??
        simulationNetwork?.sensor_nodes?.length ??
        0;

    const refinementStatistics =
        finalLocalizationResult?.refinement_statistics || null;

    const refinementApplied =
        finalLocalizationResult?.refinement_applied ?? false;

    const fitnessReduction =
        Number.isFinite(preRefinementFitness) &&
        Number.isFinite(postRefinementFitness) &&
        preRefinementFitness > 0
            ? ((preRefinementFitness - postRefinementFitness) /
                preRefinementFitness) * 100
            : null;


    // ==========================================
    // Actual Convergence Data
    // ==========================================

    const graphData = currentSnapshot?.convergence
        ? currentSnapshot.convergence.map((value, index) => ({
            iteration: index + 1,
            fitness: value
        }))
        : [];


    // ==========================================
    // Animation Speed
    // ==========================================

    const getAnimationSpeed = () => {

        switch (speed) {

            case "Slow":
                return 1000;

            case "Fast":
                return 150;

            default:
                return 500;

        }

    };


    // ==========================================
    // Fetch Backend Trace
    // ==========================================

    const loadTrace = async () => {

        if (!network) {
            setError(
                "Please generate a wireless sensor network before starting the simulation."
            );
            return false;
        }

        // Cancel any older request before starting a new trace request.
        if (activeTraceRequestRef.current) {
            activeTraceRequestRef.current.abort();
        }

        // Capture the exact network used to build this request.
        const requestNetwork = network;

        const requestController = new AbortController();
        activeTraceRequestRef.current = requestController;

        setLoading(true);
        setError("");
        setRunning(false);
        setTrace([]);
        setCurrentSnapshotIndex(0);
        setIteration(0);
        setFinalLocalizationResult(null);
        setFinalAnalytics(null);
        setExecutionTime(null);

        try {

            const requestBody = {

                network_width:
                    network.network_width || 100,

                network_height:
                    network.network_height || 100,

                sensor_nodes:
                    network.sensor_nodes.length,

                anchor_nodes:
                    network.anchor_nodes.length,

                communication_range:
                    network.communication_range || 40,

                deployment:
                    network.deployment || "Random",

                algorithm: algorithm,

                seed:
                    network.seed || 12345,

                max_iterations: 100

            };


            const response = await fetch(
                `${API_URL}/localization/trace`,
                {
                    method: "POST",

                    headers: {
                        "Content-Type": "application/json"
                    },

                    body: JSON.stringify(requestBody),
                    signal: requestController.signal
                }
            );


            if (!response.ok) {

                const errorData = await response.json();

                throw new Error(
                    errorData.detail
                        ? JSON.stringify(errorData.detail)
                        : `API request failed: ${response.status}`
                );

            }


            const data = await response.json();

            // Do not apply a response if its request was invalidated.
            if (
                requestController.signal.aborted ||
                activeTraceRequestRef.current !== requestController ||
                networkRef.current !== requestNetwork
            ) {
                return false;
            }

            console.log("========== TRACE NETWORK DEBUG ==========");

console.log(
    "Request body:",
    requestBody
);

console.log(
    "First 5 backend sensors:",
    data.network.sensor_nodes.slice(0, 5)
);

console.log(
    "First 5 backend anchors:",
    data.network.anchor_nodes.slice(0, 5)
);

console.log(
    "Selected sensor ID:",
    selectedSensorId
);

console.log(
    "Trace snapshot count:",
    data.trace.length
);

console.log("=========================================");
console.log("FIRST TRACE SNAPSHOT:", data.trace[0]);

console.log(
    "LAST TRACE SNAPSHOT:",
    data.trace[data.trace.length - 1]
);


            if (!Array.isArray(data.trace) || data.trace.length === 0) {
                throw new Error(
                    "The backend returned an empty simulation trace."
                );
            }


            // Store actual backend network

            setSimulationNetwork(data.network);


            // Store actual execution snapshots

            setTrace(data.trace);


            // Start from first snapshot

            setCurrentSnapshotIndex(0);


            // Store actual iteration count

            setMaxIterations(
                data.trace_statistics?.total_iterations || 100
            );


            // Keep the final backend result separate from intermediate trace snapshots.
            const result = data.localization_result || null;
            const analytics =
                data.analytics ||
                result?.analytics ||
                null;

            setFinalLocalizationResult(result);
            setFinalAnalytics(analytics);

            setExecutionTime(
                result?.execution_time ??
                data.execution_time ??
                null
            );


            setIteration(
                data.trace[0]?.iteration || 0
            );

            return true;

        } catch (err) {

            if (err.name === "AbortError") {
                return false;
            }

            if (activeTraceRequestRef.current === requestController) {
                console.error(
                    "Localization trace error:",
                    err
                );

                setError(
                    err.message || "Unable to load simulation trace."
                );
            }

            return false;

        } finally {

            if (activeTraceRequestRef.current === requestController) {
                activeTraceRequestRef.current = null;
                setLoading(false);
            }

        }

    };


    // ==========================================
    // Play Simulation
    // ==========================================

    const handlePlay = async () => {

        if (loading) return;

        if (trace.length === 0) {

            const success = await loadTrace();

            if (success) {
                setRunning(true);
            }

            return;
        }


        if (currentSnapshotIndex >= trace.length - 1) {
            setCurrentSnapshotIndex(0);
        }

        setRunning(true);

    };


    // ==========================================
    // Pause Simulation
    // ==========================================

    const handlePause = () => {

        setRunning(false);

    };


    // ==========================================
    // Reset Simulation
    // ==========================================

    const handleReset = () => {

        setRunning(false);

        setCurrentSnapshotIndex(0);

        setIteration(0);

        setError("");

    };


    // ==========================================
    // Advance One Actual Backend Snapshot
    // ==========================================

    const handleStep = () => {

        if (running || loading || trace.length === 0) return;

        setCurrentSnapshotIndex(previous =>
            Math.min(previous + 1, trace.length - 1)
        );

    };


    // ==========================================
    // Algorithm Change
    // ==========================================

    useEffect(() => {

        // Stop playback and invalidate any request for the previous algorithm.
        setRunning(false);

        if (activeTraceRequestRef.current) {
            activeTraceRequestRef.current.abort();
            activeTraceRequestRef.current = null;
        }

        setLoading(false);

        // Clear data belonging to the previous algorithm.
        setTrace([]);

        setCurrentSnapshotIndex(0);

        setIteration(0);

        setExecutionTime(null);
        setFinalLocalizationResult(null);
        setFinalAnalytics(null);

        setError("");

    }, [algorithm]);


    // ==========================================
    // Trace Playback Engine
    // ==========================================

    useEffect(() => {

        if (!running || trace.length === 0) return;


        const timer = setInterval(() => {

            setCurrentSnapshotIndex(previous => {

                if (previous >= trace.length - 1) {

                    setRunning(false);

                    return previous;

                }

                return previous + 1;

            });

        }, getAnimationSpeed());


        return () => clearInterval(timer);

    }, [running, speed, trace.length]);


    // ==========================================
    // Update Current Iteration
    // ==========================================

    useEffect(() => {

        if (!currentSnapshot) {
            setIteration(0);
            return;
        }

        setIteration(currentSnapshot.iteration);

    }, [currentSnapshot]);


    // ==========================================
    // JSX
    // ==========================================

    return (

        <div className="dashboard-container">

            <Sidebar />

            <main className="dashboard-content">


                {/* ======================================
                    Page Header
                ======================================= */}

                <div className="page-header">

                    <h1>Algorithm Visualizer</h1>

                    <p>
                        Observe actual optimization iterations and
                        wireless sensor localization using a Digital Twin.
                    </p>

                </div>


                {/* ======================================
                    Control Panel
                ======================================= */}

                <ControlPanel
                    algorithm={algorithm}
                    setAlgorithm={setAlgorithm}
                    speed={speed}
                    setSpeed={setSpeed}
                    running={running}
                    iteration={iteration}
                    maxIterations={maxIterations}
                    onPlay={handlePlay}
                    onPause={handlePause}
                    onStep={handleStep}
                    canStep={
                        !running &&
                        !loading &&
                        trace.length > 0 &&
                        currentSnapshotIndex < trace.length - 1
                    }
                    onReset={handleReset}
                />


                {/* ======================================
                    Loading and Error Messages
                ======================================= */}

                {loading && (

                    <div className="visualizer-card">

                        <h3>Preparing Simulation...</h3>

                        <p>
                            Executing the selected optimization algorithm
                            and collecting actual iteration snapshots.
                        </p>

                    </div>

                )}


                {error && (

                    <div className="visualizer-card">

                        <h3>Simulation Error</h3>

                        <p>{error}</p>

                    </div>

                )}


                {/* ======================================
                    Current Algorithm Phase
                ======================================= */}

                {currentSnapshot && (

                    <div className="visualizer-card">

                        <h2>
                            Iteration {currentSnapshot.iteration}
                        </h2>

                        <p>
                            Phase: {
                                currentSnapshot.phase?.replaceAll("_", " ") || "Processing"
                            }
                        </p>

                        <p>
                            Operation: {currentSnapshot.operation || "--"}
                        </p>

                        <p>
                            Snapshot: {currentSnapshotIndex + 1} / {trace.length}
                        </p>

                    </div>

                )}


                {/* ======================================
                    Final Localization Result
                ======================================= */}

                {finalLocalizationResult && (
                    <div className="visualizer-card">
                        <h2>Final Localization Results</h2>
                        <p>
                            These metrics come from the completed backend run,
                            including any accepted least-squares refinement. They
                            are separate from intermediate optimization snapshots.
                        </p>

                        <div className="metrics-grid">
                            <div className="metric-card">
                                <h3>Final RMSE</h3>
                                <h2>{finalRMSE !== null ? Number(finalRMSE).toFixed(3) : "--"}</h2>
                            </div>
                            <div className="metric-card">
                                <h3>Mean Localization Error</h3>
                                <h2>{finalMLE !== null ? Number(finalMLE).toFixed(3) : "--"}</h2>
                            </div>
                            <div className="metric-card">
                                <h3>Localization Coverage</h3>
                                <h2>{coverageRate !== null ? `${Number(coverageRate).toFixed(1)}%` : "--"}</h2>
                            </div>
                            <div className="metric-card">
                                <h3>Localization Success</h3>
                                <h2>{successRate !== null ? `${Number(successRate).toFixed(1)}%` : "--"}</h2>
                            </div>
                        </div>

                        <div style={{
                            display: "flex",
                            gap: "22px",
                            flexWrap: "wrap",
                            marginTop: "18px"
                        }}>
                            <span>
                                Localized nodes: <strong>
                                    {localizedNodes !== null ? `${localizedNodes} / ${totalNodes}` : "--"}
                                </strong>
                            </span>
                            <span>
                                Execution time: <strong>
                                    {executionTime !== null ? `${Number(executionTime).toFixed(3)} s` : "--"}
                                </strong>
                            </span>
                            <span>
                                Refinement: <strong>{refinementApplied ? "Applied" : "Not applied"}</strong>
                            </span>
                        </div>

                        {(preRefinementFitness !== null || postRefinementFitness !== null) && (
                            <div style={{ marginTop: "18px" }}>
                                <h3>Least-Squares Refinement</h3>
                                <div style={{
                                    display: "flex",
                                    gap: "22px",
                                    flexWrap: "wrap"
                                }}>
                                    <span>
                                        Fitness before: <strong>
                                            {preRefinementFitness !== null ? Number(preRefinementFitness).toFixed(3) : "--"}
                                        </strong>
                                    </span>
                                    <span>
                                        Fitness after: <strong>
                                            {postRefinementFitness !== null ? Number(postRefinementFitness).toFixed(3) : "--"}
                                        </strong>
                                    </span>
                                    <span>
                                        Fitness reduction: <strong>
                                            {fitnessReduction !== null ? `${fitnessReduction.toFixed(2)}%` : "--"}
                                        </strong>
                                    </span>
                                </div>

                                {refinementStatistics && (
                                    <p style={{ marginTop: "12px" }}>
                                        Nodes refined: <strong>{refinementStatistics.refined_nodes ?? "--"}</strong>
                                        {" · "}Accepted: <strong>{refinementStatistics.accepted_refinements ?? "--"}</strong>
                                        {" · "}Skipped (insufficient anchors): <strong>{refinementStatistics.skipped_insufficient_anchors ?? "--"}</strong>
                                    </p>
                                )}
                            </div>
                        )}

                        <p style={{
                            marginTop: "14px",
                            fontSize: "0.9rem",
                            color: "#94a3b8"
                        }}>
                            Coverage means an estimated position exists. Success means
                            the position error is within the backend accuracy threshold.
                            Lower range-residual fitness does not necessarily guarantee
                            lower coordinate RMSE.
                        </p>
                    </div>
                )}

                {/* ======================================
                    Physical Network and Population Twin
                ======================================= */}

                <div className="visualizer-container">


                    {/* Physical Network */}

                    <PhysicalNetwork
                        network={simulationNetwork}
                        trace={trace}
                        currentSnapshotIndex={currentSnapshotIndex}
                    />


                    {/* ======================================
                        Population Visualization
                    ======================================= */}

                    <div className="visualizer-card">

                        <h2>Optimization Population - Digital Twin</h2>

                        <p>
                            Actual candidate positions from the algorithm population
                        </p>


                        {/* Population Information */}

                        <div style={{
                            display: "flex",
                            gap: "20px",
                            flexWrap: "wrap",
                            marginBottom: "15px"
                        }}>

                            <span>
                                Population: <strong>
                                    {populationIndividuals.length}
                                </strong>
                            </span>

                            <span>
                                Candidate Positions: <strong>
                                    {candidateSensorCount}
                                </strong>
                            </span>

                            <span>
                                Phase: <strong>
                                    {currentSnapshot?.phase?.replaceAll("_", " ") || "Waiting"}
                                </strong>
                            </span>

                        </div>


                        {/* Population Visualization */}

                        <svg
                            width="100%"
                            height="580"
                            viewBox={`0 0 ${
                                (simulationNetwork?.network_width || 100) * 1.8
                            } ${
                                simulationNetwork?.network_height || 100
                            }`}
                            preserveAspectRatio="xMidYMid meet"
                            style={{
                                background: "#f8fafc",
                                borderRadius: "10px",
                                border: "1px solid #e2e8f0"
                            }}
                        >


                            {/* Candidate Positions from All Individuals */}

                            {populationIndividuals.map(
                                (individual, individualIndex) =>

                                    Object.entries(
                                        individual.position || {}
                                    ).map(([sensorId, position]) => {

                                        if (
                                            !Number.isFinite(position?.x) ||
                                            !Number.isFinite(position?.y)
                                        ) {
                                            return null;
                                        }

                                        return (

                                            <circle
                                                key={`candidate-${individualIndex}-${sensorId}`}
                                                cx={displayPopulationX(position.x)}
                                                cy={position.y}
                                                r="0.65"
                                                fill="#f59e0b"
                                                opacity="0.22"
                                            />

                                        );

                                    })

                            )}


                            {/* Anchor Nodes */}

                            {simulationNetwork?.anchor_nodes?.map(anchor => (

                                <circle
                                    key={`population-anchor-${anchor.id}`}
                                    cx={displayPopulationX(anchor.x)}
                                    cy={anchor.y}
                                    r="1.8"
                                    fill="#2563eb"
                                    stroke="#ffffff"
                                    strokeWidth="0.3"
                                />

                            ))}


                            {/* Best Estimated Solution */}

                            {currentSnapshot?.best_position &&

                                estimatedSensors.map(sensor => (

                                    <circle
                                        key={`population-best-${sensor.id}`}
                                        cx={displayPopulationX(sensor.x)}
                                        cy={sensor.y}
                                        r="1.4"
                                        fill="#16a34a"
                                        stroke="#ffffff"
                                        strokeWidth="0.3"
                                    />

                                ))

                            }

                        </svg>


                        {/* Legend */}

                        <div style={{
                            display: "flex",
                            gap: "22px",
                            flexWrap: "wrap",
                            marginTop: "16px",
                            justifyContent: "center"
                        }}>

                            <span style={{ color: "#f59e0b" }}>
                                ● Population Candidates
                            </span>

                            <span style={{ color: "#16a34a" }}>
                                ● Best Estimated Positions
                            </span>

                            <span style={{ color: "#2563eb" }}>
                                ● Anchor Nodes
                            </span>

                        </div>

                    </div>


                    {/* ======================================
                        Sensor-Level Analysis
                    ======================================= */}

                    <div className="visualizer-card sensor-analysis-card">

                        <h2>Sensor-Level Analysis</h2>

                        <p>
                            Inspect actual candidate positions and the best-position
                            history of one sensor throughout the optimization trace.
                        </p>

                        <div style={{
                            display: "flex",
                            alignItems: "center",
                            gap: "14px",
                            flexWrap: "wrap",
                            margin: "18px 0"
                        }}>

                            <label htmlFor="sensor-analysis-select">
                                <strong>Select Sensor:</strong>
                            </label>

                            <select
                                id="sensor-analysis-select"
                                value={selectedSensorId}
                                onChange={event =>
                                    setSelectedSensorId(event.target.value)
                                }
                                disabled={!simulationNetwork?.sensor_nodes?.length}
                                style={{
                                    minWidth: "180px",
                                    padding: "10px 12px",
                                    border: "1px solid #cbd5e1",
                                    borderRadius: "8px",
                                    background: "#ffffff",
                                    color: "#1e293b"
                                }}
                            >

                                {simulationNetwork?.sensor_nodes?.map(sensor => (
                                    <option
                                        key={sensor.id}
                                        value={String(sensor.id)}
                                    >
                                        Sensor {sensor.id}
                                    </option>
                                ))}

                            </select>

                            <span>
                                Candidate positions:{" "}
                                <strong>{selectedSensorCandidates.length}</strong>
                            </span>

                            <span>
                                Recorded best positions:{" "}
                                <strong>{selectedSensorTrajectory.length}</strong>
                            </span>

                        </div>


                        {selectedSensor ? (

                            <>

                                <svg
                                    width="100%"
                                    height="360"
                                    viewBox={`0 0 ${networkWidth} ${networkHeight}`}
                                    preserveAspectRatio="xMidYMid meet"
                                    style={{
                                        background: "#f8fafc",
                                        border: "1px solid #e2e8f0",
                                        borderRadius: "10px"
                                    }}
                                >

                                    {/* Actual ground-truth sensor position */}

                                    <circle
                                        cx={selectedSensor.x}
                                        cy={selectedSensor.y}
                                        r="2.2"
                                        fill="#2563eb"
                                        stroke="#ffffff"
                                        strokeWidth="0.5"
                                    />


                                    {/* Candidate positions for the selected sensor */}

                                    {selectedSensorCandidates.map(candidate => (

                                        <circle
                                            key={`sensor-candidate-${candidate.id}`}
                                            cx={candidate.x}
                                            cy={candidate.y}
                                            r="1.15"
                                            fill="#f59e0b"
                                            opacity="0.65"
                                        />

                                    ))}


                                    {/* Best-position trajectory from actual trace snapshots */}

                                    {selectedSensorTrajectory.length > 1 && (

                                        <polyline
                                            points={trajectoryPoints}
                                            fill="none"
                                            stroke="#16a34a"
                                            strokeWidth="0.55"
                                            strokeDasharray="1.2 0.7"
                                            opacity="0.9"
                                        />

                                    )}


                                    {/* Current best estimated position */}

                                    {selectedSensorBestPosition &&
                                        Number.isFinite(selectedSensorBestPosition.x) &&
                                        Number.isFinite(selectedSensorBestPosition.y) && (

                                            <circle
                                                cx={selectedSensorBestPosition.x}
                                                cy={selectedSensorBestPosition.y}
                                                r="2"
                                                fill="#16a34a"
                                                stroke="#ffffff"
                                                strokeWidth="0.5"
                                            />

                                    )}


                                    {/* Anchor nodes for spatial reference */}

                                    {simulationNetwork?.anchor_nodes?.map(anchor => (

                                        <circle
                                            key={`sensor-analysis-anchor-${anchor.id}`}
                                            cx={anchor.x}
                                            cy={anchor.y}
                                            r="1.4"
                                            fill="#64748b"
                                            opacity="0.75"
                                        />

                                    ))}

                                </svg>


                                {/* Selected sensor coordinate details */}

                                <div style={{
                                    display: "flex",
                                    gap: "18px",
                                    flexWrap: "wrap",
                                    justifyContent: "center",
                                    marginTop: "16px"
                                }}>

                                    <span>
                                        Actual position:{" "}
                                        <strong>
                                            ({Number(selectedSensor.x).toFixed(2)},{" "}
                                            {Number(selectedSensor.y).toFixed(2)})
                                        </strong>
                                    </span>

                                    <span>
                                        Best estimate:{" "}
                                        <strong>
                                            {selectedSensorBestPosition
                                                ? `(${Number(selectedSensorBestPosition.x).toFixed(2)}, ${Number(selectedSensorBestPosition.y).toFixed(2)})`
                                                : "Not available in this snapshot"}
                                        </strong>
                                    </span>

                                </div>


                                <div style={{
                                    display: "flex",
                                    gap: "22px",
                                    flexWrap: "wrap",
                                    justifyContent: "center",
                                    marginTop: "16px"
                                }}>

                                    <span style={{ color: "#f59e0b" }}>
                                        ● Candidate positions
                                    </span>

                                    <span style={{ color: "#2563eb" }}>
                                        ● Actual sensor position
                                    </span>

                                    <span style={{ color: "#16a34a" }}>
                                        ● Best estimate / trajectory
                                    </span>

                                    <span style={{ color: "#64748b" }}>
                                        ● Anchor nodes
                                    </span>

                                </div>


                                <p style={{
                                    marginTop: "14px",
                                    fontSize: "0.9rem",
                                    color: "#64748b",
                                    textAlign: "center"
                                }}>
                                    Candidate dots are shown only when the current
                                    backend snapshot contains population coordinates.
                                    The trajectory connects best estimates recorded
                                    in the returned trace; it does not interpolate
                                    or invent positions.
                                </p>

                            </>

                        ) : (

                            <p>
                                Generate a network to inspect an individual sensor.
                            </p>

                        )}

                    </div>

                </div>


                {/* ======================================
                    Optimization Trace Metrics
                ======================================= */}

                <div className="metrics-grid">

                    <div className="metric-card">
                        <h3>Current Trace Fitness</h3>
                        <h2>
                            {traceFitness !== null
                                ? Number(traceFitness).toFixed(3)
                                : "--"}
                        </h2>
                    </div>

                    <div className="metric-card">
                        <h3>Final RMSE</h3>
                        <h2>
                            {finalRMSE !== null
                                ? Number(finalRMSE).toFixed(3)
                                : "--"}
                        </h2>
                    </div>

                    <div className="metric-card">
                        <h3>Localization Success</h3>
                        <h2>
                            {successRate !== null
                                ? `${Number(successRate).toFixed(1)}%`
                                : "--"}
                        </h2>
                    </div>

                    <div className="metric-card">
                        <h3>Execution Time</h3>
                        <h2>
                            {executionTime !== null
                                ? `${Number(executionTime).toFixed(3)} s`
                                : "--"}
                        </h2>
                    </div>

                </div>


                {/* ======================================
                    Convergence Graph
                ======================================= */}

                <div className="visualizer-card">

                    <h2>Actual Fitness Convergence</h2>

                    <ResponsiveContainer
                        width="100%"
                        height={320}
                    >

                        <LineChart data={graphData}>

                            <CartesianGrid
                                strokeDasharray="3 3"
                            />

                            <XAxis
                                dataKey="iteration"
                                label={{
                                    value: "Iteration",
                                    position: "insideBottom",
                                    offset: -5
                                }}
                            />

                            <YAxis />

                            <Tooltip />

                            <Line
                                type="monotone"
                                dataKey="fitness"
                                stroke="#2563eb"
                                strokeWidth={2}
                                dot={false}
                                isAnimationActive={false}
                            />

                        </LineChart>

                    </ResponsiveContainer>

                </div>


            </main>

        </div>

    );

}


export default AlgorithmVisualizer                
