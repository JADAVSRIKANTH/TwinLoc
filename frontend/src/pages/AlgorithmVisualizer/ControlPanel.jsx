function ControlPanel({
    algorithm,
    setAlgorithm,
    speed,
    setSpeed,
    running,
    iteration,
    maxIterations,
    onPlay,
    onPause,
    onStep,
    canStep,
    onReset
}) {
    return (
        <div className="visualizer-card">
            <div className="control-panel">

                {/* Algorithm Selection */}
                <div className="control-group">
                    <label>Algorithm</label>

                    <select
                        value={algorithm}
                        onChange={(e) =>
                            setAlgorithm(e.target.value)
                        }
                    >
                        <option value="mfo">MFO</option>
                        <option value="ga">GA</option>
                        <option value="hybrid_mfo_ga">
                            Hybrid MFO-GA
                        </option>
                        <option value="tlbo">TLBO</option>
                        <option value="bh">Black Hole</option>
                    </select>
                </div>

                {/* Animation Speed */}
                <div className="control-group">
                    <label>Animation Speed</label>

                    <select
                        value={speed}
                        onChange={(e) =>
                            setSpeed(e.target.value)
                        }
                    >
                        <option value="Slow">Slow</option>
                        <option value="Normal">Normal</option>
                        <option value="Fast">Fast</option>
                    </select>
                </div>

                {/* Control Buttons */}
                <div className="button-group">
                    <button
                        onClick={onPlay}
                        disabled={running}
                    >
                        ▶ Play
                    </button>

                    <button
                        onClick={onPause}
                        disabled={!running}
                    >
                        ⏸ Pause
                    </button>

                    <button
                        onClick={onStep}
                        disabled={!canStep}
                        title="Advance by one recorded backend snapshot"
                    >
                        ⏭ Step
                    </button>

                    <button onClick={onReset}>
                        ↺ Reset
                    </button>
                </div>

                {/* Iteration Counter */}
                <div className="iteration-box">
                    <strong>Iteration</strong>

                    <span>
                        {iteration} / {maxIterations}
                    </span>
                </div>

            </div>
        </div>
    );
}

export default ControlPanel;