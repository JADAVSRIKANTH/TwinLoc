
import { createContext, useContext, useEffect, useState } from "react";

const NetworkContext = createContext();

export function NetworkProvider({ children }) {

    // ---------------- Network ----------------

    const [network, setNetworkState] = useState(() => {
        const saved = localStorage.getItem("network");
        return saved ? JSON.parse(saved) : null;
    });

    // ---------------- Simulation ----------------

    const [simulationResult, setSimulationResult] = useState(() => {
        const saved = localStorage.getItem("simulationResult");
        return saved ? JSON.parse(saved) : null;
    });

    // ---------------- Analytics ----------------

    const [comparisonResults, setComparisonResults] = useState(() => {
        const saved = localStorage.getItem("comparisonResults");
        return saved ? JSON.parse(saved) : [];
    });

    // ---------------- Set New Network ----------------

    const setNetwork = (newNetwork) => {

        const updatedNetwork =
            typeof newNetwork === "function"
                ? newNetwork(network)
                : newNetwork;

        setNetworkState(updatedNetwork);

        // Clear previous results when a new network is generated
        if (updatedNetwork !== network) {

            setSimulationResult(null);
            setComparisonResults([]);

            localStorage.removeItem("simulationResult");
            localStorage.removeItem("comparisonResults");
        }
    };

    // ---------------- Save Network ----------------

    useEffect(() => {

        if (network) {
            localStorage.setItem(
                "network",
                JSON.stringify(network)
            );
        } else {
            localStorage.removeItem("network");
        }

    }, [network]);

    // ---------------- Save Simulation ----------------

    useEffect(() => {

        if (simulationResult) {
            localStorage.setItem(
                "simulationResult",
                JSON.stringify(simulationResult)
            );
        } else {
            localStorage.removeItem("simulationResult");
        }

    }, [simulationResult]);

    // ---------------- Save Comparison ----------------

    useEffect(() => {

        if (comparisonResults.length > 0) {
            localStorage.setItem(
                "comparisonResults",
                JSON.stringify(comparisonResults)
            );
        } else {
            localStorage.removeItem("comparisonResults");
        }

    }, [comparisonResults]);

    // ---------------- Clear All ----------------

    const clearProjectData = () => {

        setNetworkState(null);

        setSimulationResult(null);

        setComparisonResults([]);

        localStorage.removeItem("network");
        localStorage.removeItem("simulationResult");
        localStorage.removeItem("comparisonResults");
    };

    // ---------------- Context Provider ----------------

    return (

        <NetworkContext.Provider
            value={{

                network,
                setNetwork,

                simulationResult,
                setSimulationResult,

                comparisonResults,
                setComparisonResults,

                clearProjectData,

            }}
        >

            {children}

        </NetworkContext.Provider>

    );
}

// ---------------- Custom Hook ----------------

export function useNetwork() {
    return useContext(NetworkContext);
}
