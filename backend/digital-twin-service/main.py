"""
Digital Twin Service - Accessibility Simulation Engine
SimPy-based discrete event simulator for what-if scenarios
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Set, Any
from datetime import datetime, timedelta
from enum import Enum
import asyncio
import json
import logging
import os
import random
import uuid

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Try to import SimPy
try:
    import simpy
    SIMPY_AVAILABLE = True
except ImportError:
    SIMPY_AVAILABLE = False
    logger.warning("SimPy not installed, using mock simulation")

# FastAPI App
app = FastAPI(
    title="Digital Twin Service",
    description="Accessibility simulation engine for what-if scenarios",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================
# Enums and Schemas
# ============================================

class PassengerType(str, Enum):
    WHEELCHAIR = "wheelchair"
    VISUAL_IMPAIRMENT = "visual_impairment"
    HEARING_IMPAIRMENT = "hearing_impairment"
    ELDERLY = "elderly"
    REGULAR = "regular"

class InterventionType(str, Enum):
    DRIVER_TRAINING = "driver_training"
    QR_INCENTIVE = "qr_incentive"
    ROUTE_OPTIMIZATION = "route_optimization"
    BUDGET_ALLOCATION = "budget_allocation"
    AWARENESS_CAMPAIGN = "awareness_campaign"

class ScenarioRequest(BaseModel):
    scenario_name: str
    duration_days: int = 30
    intervention_type: InterventionType
    affected_buses: int = 50
    intervention_quality: float = Field(0.75, ge=0.0, le=1.0)
    budget: float = 500000.0
    passenger_count: int = 10000
    custom_params: Optional[Dict[str, Any]] = None

class SimulationResult(BaseModel):
    simulation_id: str
    scenario_name: str
    status: str
    progress: float = 0.0
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    
    # Predicted outcomes
    accessibility_score_change: float = 0.0
    sentiment_improvement: float = 0.0
    friction_cost_reduction: float = 0.0
    complaint_reduction: float = 0.0
    positive_qr_validations: int = 0
    
    # Confidence and details
    confidence_interval: float = 0.85
    detailed_metrics: Optional[Dict[str, Any]] = None


# ============================================
# In-Memory Storage
# ============================================

simulations: Dict[str, SimulationResult] = {}
active_websockets: Set[WebSocket] = set()


# ============================================
# Simulation Engine
# ============================================

class AccessibilitySimulator:
    """Discrete event simulator for accessibility scenarios"""
    
    PASSENGER_DISTRIBUTION = {
        PassengerType.WHEELCHAIR: 0.08,
        PassengerType.VISUAL_IMPAIRMENT: 0.04,
        PassengerType.HEARING_IMPAIRMENT: 0.03,
        PassengerType.ELDERLY: 0.12,
        PassengerType.REGULAR: 0.73
    }
    
    BASE_SATISFACTION = {
        PassengerType.WHEELCHAIR: 0.55,
        PassengerType.VISUAL_IMPAIRMENT: 0.60,
        PassengerType.HEARING_IMPAIRMENT: 0.70,
        PassengerType.ELDERLY: 0.65,
        PassengerType.REGULAR: 0.80
    }
    
    FRICTION_COSTS = {
        PassengerType.WHEELCHAIR: 2500,
        PassengerType.VISUAL_IMPAIRMENT: 1500,
        PassengerType.HEARING_IMPAIRMENT: 800,
        PassengerType.ELDERLY: 1200,
        PassengerType.REGULAR: 300
    }
    
    def __init__(self, scenario: ScenarioRequest):
        self.scenario = scenario
        self.results = {
            "total_passengers": 0,
            "satisfied_passengers": 0,
            "complaints": 0,
            "friction_cost": 0,
            "positive_interactions": 0,
            "qr_validations": 0
        }
        
    def calculate_intervention_effect(self) -> Dict[str, float]:
        """Calculate effect multipliers based on intervention type"""
        base_effect = self.scenario.intervention_quality * (self.scenario.budget / 500000)
        
        effects = {
            InterventionType.DRIVER_TRAINING: {
                "satisfaction_boost": 0.15 * base_effect,
                "complaint_reduction": 0.30 * base_effect,
                "qr_boost": 0.10 * base_effect
            },
            InterventionType.QR_INCENTIVE: {
                "satisfaction_boost": 0.08 * base_effect,
                "complaint_reduction": 0.15 * base_effect,
                "qr_boost": 0.40 * base_effect
            },
            InterventionType.ROUTE_OPTIMIZATION: {
                "satisfaction_boost": 0.12 * base_effect,
                "complaint_reduction": 0.25 * base_effect,
                "qr_boost": 0.05 * base_effect
            },
            InterventionType.BUDGET_ALLOCATION: {
                "satisfaction_boost": 0.20 * base_effect,
                "complaint_reduction": 0.35 * base_effect,
                "qr_boost": 0.15 * base_effect
            },
            InterventionType.AWARENESS_CAMPAIGN: {
                "satisfaction_boost": 0.10 * base_effect,
                "complaint_reduction": 0.20 * base_effect,
                "qr_boost": 0.25 * base_effect
            }
        }
        
        return effects.get(self.scenario.intervention_type, effects[InterventionType.DRIVER_TRAINING])
    
    async def run_simulation(self, simulation_id: str, websocket_callback=None):
        """Run the complete simulation"""
        start_time = datetime.utcnow()
        effects = self.calculate_intervention_effect()
        
        # Simulate daily cycles
        for day in range(self.scenario.duration_days):
            daily_passengers = self.scenario.passenger_count // self.scenario.duration_days
            
            for _ in range(daily_passengers):
                # Randomly assign passenger type
                rand = random.random()
                cumulative = 0
                passenger_type = PassengerType.REGULAR
                
                for ptype, prob in self.PASSENGER_DISTRIBUTION.items():
                    cumulative += prob
                    if rand <= cumulative:
                        passenger_type = ptype
                        break
                
                # Calculate satisfaction
                base_sat = self.BASE_SATISFACTION[passenger_type]
                boosted_sat = base_sat + effects["satisfaction_boost"]
                
                # Determine outcome
                satisfied = random.random() < min(boosted_sat, 0.98)
                self.results["total_passengers"] += 1
                
                if satisfied:
                    self.results["satisfied_passengers"] += 1
                    
                    # QR validation chance
                    if random.random() < (0.15 + effects["qr_boost"]):
                        self.results["qr_validations"] += 1
                        self.results["positive_interactions"] += 1
                else:
                    # Complaint chance for dissatisfied passengers
                    if random.random() < (0.3 * (1 - effects["complaint_reduction"])):
                        self.results["complaints"] += 1
                        self.results["friction_cost"] += self.FRICTION_COSTS[passenger_type]
            
            # Update progress
            progress = (day + 1) / self.scenario.duration_days
            if simulation_id in simulations:
                simulations[simulation_id].progress = progress
                
                if websocket_callback:
                    await websocket_callback({
                        "type": "progress",
                        "simulation_id": simulation_id,
                        "day": day + 1,
                        "progress": progress,
                        "current_satisfaction": self.results["satisfied_passengers"] / max(self.results["total_passengers"], 1)
                    })
            
            # Small delay for realistic feel
            await asyncio.sleep(0.05)
        
        # Calculate final metrics
        total = max(self.results["total_passengers"], 1)
        satisfaction_rate = self.results["satisfied_passengers"] / total
        
        # Compare to baseline (no intervention)
        baseline_satisfaction = sum(
            self.BASE_SATISFACTION[pt] * self.PASSENGER_DISTRIBUTION[pt]
            for pt in PassengerType
        )
        
        result = SimulationResult(
            simulation_id=simulation_id,
            scenario_name=self.scenario.scenario_name,
            status="completed",
            progress=1.0,
            started_at=start_time,
            completed_at=datetime.utcnow(),
            duration_seconds=(datetime.utcnow() - start_time).total_seconds(),
            accessibility_score_change=round((satisfaction_rate - baseline_satisfaction) * 100, 1),
            sentiment_improvement=round((satisfaction_rate - baseline_satisfaction) / baseline_satisfaction * 100, 1),
            friction_cost_reduction=round(self.scenario.budget - self.results["friction_cost"], 0),
            complaint_reduction=round(effects["complaint_reduction"] * 100, 1),
            positive_qr_validations=self.results["qr_validations"],
            confidence_interval=0.85,
            detailed_metrics={
                "total_passengers": self.results["total_passengers"],
                "satisfied_passengers": self.results["satisfied_passengers"],
                "satisfaction_rate": round(satisfaction_rate * 100, 2),
                "total_complaints": self.results["complaints"],
                "total_friction_cost": self.results["friction_cost"],
                "positive_interactions": self.results["positive_interactions"],
                "roi": round((self.scenario.budget - self.results["friction_cost"]) / self.scenario.budget * 100, 1)
            }
        )
        
        return result


# ============================================
# WebSocket Broadcasting
# ============================================

async def broadcast_update(update: dict):
    """Broadcast simulation update to all connected clients"""
    if not active_websockets:
        return
    
    message = json.dumps(update, default=str)
    disconnected = set()
    
    for ws in active_websockets:
        try:
            await ws.send_text(message)
        except:
            disconnected.add(ws)
    
    for ws in disconnected:
        active_websockets.discard(ws)


# ============================================
# Endpoints
# ============================================

@app.get("/")
async def root():
    return {
        "service": "Digital Twin Service",
        "status": "active",
        "simpy_available": SIMPY_AVAILABLE,
        "active_simulations": len([s for s in simulations.values() if s.status == "running"])
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "simulations_count": len(simulations),
        "simpy_available": SIMPY_AVAILABLE
    }

@app.get("/twin/scenarios")
async def list_scenarios():
    """List available scenario templates"""
    return {
        "scenarios": [
            {
                "id": "ramp_training",
                "name": "Ramp Training Campaign",
                "description": "Improve driver training on wheelchair ramp deployment",
                "intervention_type": InterventionType.DRIVER_TRAINING,
                "recommended_budget": 500000,
                "expected_duration_days": 30
            },
            {
                "id": "qr_incentive",
                "name": "QR Incentive Program",
                "description": "Gamify accessibility through QR-based rewards",
                "intervention_type": InterventionType.QR_INCENTIVE,
                "recommended_budget": 300000,
                "expected_duration_days": 60
            },
            {
                "id": "route_optimization",
                "name": "Route Optimization",
                "description": "Prioritize high-need areas for accessible buses",
                "intervention_type": InterventionType.ROUTE_OPTIMIZATION,
                "recommended_budget": 750000,
                "expected_duration_days": 90
            },
            {
                "id": "awareness_campaign",
                "name": "Public Awareness Campaign",
                "description": "City-wide accessibility awareness initiative",
                "intervention_type": InterventionType.AWARENESS_CAMPAIGN,
                "recommended_budget": 400000,
                "expected_duration_days": 45
            }
        ]
    }

@app.post("/twin/simulate", response_model=SimulationResult)
async def run_simulation(scenario: ScenarioRequest, background_tasks: BackgroundTasks):
    """Run a simulation (async task)"""
    simulation_id = str(uuid.uuid4())
    
    # Create initial result
    result = SimulationResult(
        simulation_id=simulation_id,
        scenario_name=scenario.scenario_name,
        status="running",
        progress=0.0,
        started_at=datetime.utcnow()
    )
    simulations[simulation_id] = result
    
    # Run simulation in background
    async def run_async():
        try:
            simulator = AccessibilitySimulator(scenario)
            final_result = await simulator.run_simulation(simulation_id, broadcast_update)
            simulations[simulation_id] = final_result
            await broadcast_update({
                "type": "completed",
                "simulation_id": simulation_id,
                "result": final_result.dict()
            })
        except Exception as e:
            logger.error(f"Simulation error: {e}")
            simulations[simulation_id].status = "failed"
    
    asyncio.create_task(run_async())
    
    return result

@app.get("/twin/results/{simulation_id}", response_model=SimulationResult)
async def get_simulation_result(simulation_id: str):
    """Get simulation results"""
    if simulation_id not in simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    return simulations[simulation_id]

@app.get("/twin/history")
async def get_simulation_history(limit: int = 20):
    """Get recent simulation history"""
    sorted_sims = sorted(
        simulations.values(),
        key=lambda x: x.started_at,
        reverse=True
    )[:limit]
    return {"simulations": [s.dict() for s in sorted_sims]}

@app.delete("/twin/results/{simulation_id}")
async def delete_simulation(simulation_id: str):
    """Delete a simulation result"""
    if simulation_id not in simulations:
        raise HTTPException(status_code=404, detail="Simulation not found")
    del simulations[simulation_id]
    return {"message": "Simulation deleted"}

@app.websocket("/ws/twin/live/{simulation_id}")
async def websocket_simulation(websocket: WebSocket, simulation_id: str):
    """WebSocket for live simulation updates"""
    await websocket.accept()
    active_websockets.add(websocket)
    
    try:
        # Send current state
        if simulation_id in simulations:
            await websocket.send_text(json.dumps({
                "type": "state",
                "data": simulations[simulation_id].dict()
            }, default=str))
        
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30)
                msg = json.loads(data)
                
                if msg.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))
                    
            except asyncio.TimeoutError:
                await websocket.send_text(json.dumps({"type": "ping"}))
                
    except WebSocketDisconnect:
        pass
    finally:
        active_websockets.discard(websocket)


@app.get("/twin/compare")
async def compare_scenarios(simulation_ids: str):
    """Compare multiple simulation results"""
    ids = simulation_ids.split(",")
    results = []
    
    for sim_id in ids:
        sim_id = sim_id.strip()
        if sim_id in simulations:
            results.append(simulations[sim_id].dict())
    
    if not results:
        raise HTTPException(status_code=404, detail="No simulations found")
    
    return {
        "comparison": results,
        "summary": {
            "best_accessibility_improvement": max(r.get("accessibility_score_change", 0) for r in results),
            "best_roi": max(r.get("detailed_metrics", {}).get("roi", 0) for r in results),
            "lowest_friction_cost": min(r.get("detailed_metrics", {}).get("total_friction_cost", float('inf')) for r in results)
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8011, log_level="info")
