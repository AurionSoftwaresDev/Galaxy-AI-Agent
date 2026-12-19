"""Explicit, user-started Ollama model downloads with pollable progress."""

import json
import threading
import uuid
from urllib.request import Request, urlopen

from fastapi import Response, status

from source.config.toolConfigurations.providerConfig import PROVIDER_OLLAMA_BASE_URL
from source.models.serverModels.Settings.ollamaPullModel import OllamaPullRequest

_jobs : dict[str, dict[str, object]] = {}
_jobs_lock = threading.Lock()


def _pull_model(job_id : str, model : str) -> None:
    
    request = Request(
        f"{PROVIDER_OLLAMA_BASE_URL}/api/pull",
        data = json.dumps(
            obj = {
                "model" : model,
                "stream" : True
            }
        ).encode(encoding = "utf-8"),
        
        headers = {"Content-Type" : "application/json"},
        method = "POST",
    )
    
    try:
        
        with urlopen(request, timeout = 60) as response:
            
            for line in response:
                
                if not line.strip():
                    
                    continue
                
                update = json.loads(line.decode("utf-8"))
                
                if not isinstance(update, dict):
                    
                    continue
                
                total = update.get("total")
                
                completed = update.get("completed")
                
                progress = (
                    round(completed * 100 / total)
                    if isinstance(
                        total,
                        (
                            int,
                            float
                        )
                    ) and total > 0 and isinstance(
                        completed,
                        (
                            int,
                            float
                        )    
                    ) else None
                )
                
                with _jobs_lock:
                    
                    job = _jobs.get(job_id)
                    
                    if job is None:
                        
                        return
                    
                    job.update(
                        {
                            "status" : update.get(
                                "status",
                                "Downloading"
                            ),
                            "progress" : progress,
                        }
                    )
                
                if update.get("error"):
                    
                    raise RuntimeError(
                        str(
                            object = update["error"]
                        )[:400]
                    )
                
                if update.get("status") == "success":
                    
                    with _jobs_lock:
                        
                        _jobs[job_id].update(
                            {
                                "state" : "complete",
                                "status" : "Model is ready",
                                "progress" : 100,
                            }
                        )
                    
                    return
        
        with _jobs_lock:
            
            _jobs[job_id].update(
                {
                    "state" : "complete", 
                    "status" : "Model is ready", 
                    "progress" : 100
                }
            )
    
    except Exception as error:
        
        with _jobs_lock:
            
            if job_id in _jobs:
                
                _jobs[job_id].update(
                    {
                        "state" : "failed", 
                        "status" : str(error)[:400]
                     }
                )


def startOllamaModelPull(
    request : OllamaPullRequest, 
    response : Response
) -> dict[str, object]:
    
    job_id = uuid.uuid4().hex
    
    with _jobs_lock:
        
        completed_jobs = [
            key for key, job in _jobs.items() if job.get("state") in {"complete", "failed"}
        ]
        
        for old_job in completed_jobs[:max(0, len(_jobs) - 49)]:
            
            _jobs.pop(old_job, None)
        
        _jobs[job_id] = {
            "job_id" : job_id,
            "model" : request.model,
            "state" : "running",
            "status" : "Starting download",
            "progress" : None,
        }
    
    threading.Thread(target = _pull_model, args = (job_id, request.model), daemon = True).start()
    
    response.status_code = status.HTTP_202_ACCEPTED
    
    return {"success" : True, **_jobs[job_id]}


def getOllamaModelPull(job_id : str, response : Response) -> dict[str, object]:
    
    with _jobs_lock:
        
        job = _jobs.get(job_id)
        
        if job is None:
            
            response.status_code = status.HTTP_404_NOT_FOUND
            
            return {"success" : False, "error" : "Download job was not found."}
        
        return {"success" : True, **job}