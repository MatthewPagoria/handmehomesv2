"""
Background Job Processing Service

This module provides background job processing capabilities for property scanning,
analysis, and notification tasks.
"""

import time
import threading
import queue
import logging
from typing import Dict, List, Callable, Optional, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import json


class JobStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Job:
    """Background job definition"""
    id: str
    name: str
    function: Callable
    args: tuple = field(default_factory=tuple)
    kwargs: dict = field(default_factory=dict)
    priority: int = 1  # Higher number = higher priority
    max_retries: int = 3
    retry_delay: int = 60  # seconds
    timeout: int = 300  # seconds
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    status: JobStatus = JobStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    retry_count: int = 0


class JobQueue:
    """Priority job queue implementation"""
    
    def __init__(self):
        self._queue = queue.PriorityQueue()
        self._jobs = {}  # job_id -> Job
        self._lock = threading.Lock()
    
    def add_job(self, job: Job) -> str:
        """Add a job to the queue"""
        with self._lock:
            self._jobs[job.id] = job
            self._queue.put((-job.priority, job.created_at, job.id))
        return job.id
    
    def get_job(self, timeout: Optional[float] = None) -> Optional[Job]:
        """Get the next job from the queue"""
        try:
            _, _, job_id = self._queue.get(timeout=timeout)
            with self._lock:
                job = self._jobs.get(job_id)
                if job and job.status == JobStatus.PENDING:
                    job.status = JobStatus.RUNNING
                    job.started_at = datetime.now()
                    return job
            return None
        except queue.Empty:
            return None
    
    def update_job(self, job_id: str, **updates) -> bool:
        """Update job status and metadata"""
        with self._lock:
            if job_id in self._jobs:
                job = self._jobs[job_id]
                for key, value in updates.items():
                    if hasattr(job, key):
                        setattr(job, key, value)
                return True
        return False
    
    def get_job_status(self, job_id: str) -> Optional[Job]:
        """Get job status"""
        with self._lock:
            return self._jobs.get(job_id)
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a pending job"""
        with self._lock:
            if job_id in self._jobs:
                job = self._jobs[job_id]
                if job.status == JobStatus.PENDING:
                    job.status = JobStatus.CANCELLED
                    return True
        return False
    
    def get_all_jobs(self) -> List[Job]:
        """Get all jobs"""
        with self._lock:
            return list(self._jobs.values())


class BackgroundJobProcessor:
    """Background job processor with worker threads"""
    
    def __init__(self, num_workers: int = 2):
        self.num_workers = num_workers
        self.job_queue = JobQueue()
        self.workers = []
        self.running = False
        self.logger = logging.getLogger(__name__)
        
        logging.basicConfig(level=logging.INFO)
    
    def start(self):
        """Start the job processor"""
        if self.running:
            return
        
        self.running = True
        self.workers = []
        
        for i in range(self.num_workers):
            worker = threading.Thread(target=self._worker_loop, args=(i,))
            worker.daemon = True
            worker.start()
            self.workers.append(worker)
        
        self.logger.info(f"Started {self.num_workers} background workers")
    
    def stop(self):
        """Stop the job processor"""
        self.running = False
        
        for worker in self.workers:
            worker.join(timeout=5)
        
        self.logger.info("Stopped background job processor")
    
    def submit_job(self, name: str, function: Callable, *args, priority: int = 1, 
                   max_retries: int = 3, timeout: int = 300, **kwargs) -> str:
        """Submit a job for background processing"""
        job_id = f"{name}_{int(time.time() * 1000)}"
        
        job = Job(
            id=job_id,
            name=name,
            function=function,
            args=args,
            kwargs=kwargs,
            priority=priority,
            max_retries=max_retries,
            timeout=timeout
        )
        
        self.job_queue.add_job(job)
        self.logger.info(f"Submitted job {job_id}: {name}")
        return job_id
    
    def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get job status as dictionary"""
        job = self.job_queue.get_job_status(job_id)
        if job:
            return {
                'id': job.id,
                'name': job.name,
                'status': job.status.value,
                'created_at': job.created_at.isoformat(),
                'started_at': job.started_at.isoformat() if job.started_at else None,
                'completed_at': job.completed_at.isoformat() if job.completed_at else None,
                'retry_count': job.retry_count,
                'error': job.error,
                'result': job.result
            }
        return None
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a job"""
        return self.job_queue.cancel_job(job_id)
    
    def get_queue_stats(self) -> Dict:
        """Get queue statistics"""
        jobs = self.job_queue.get_all_jobs()
        
        stats = {
            'total_jobs': len(jobs),
            'pending': len([j for j in jobs if j.status == JobStatus.PENDING]),
            'running': len([j for j in jobs if j.status == JobStatus.RUNNING]),
            'completed': len([j for j in jobs if j.status == JobStatus.COMPLETED]),
            'failed': len([j for j in jobs if j.status == JobStatus.FAILED]),
            'cancelled': len([j for j in jobs if j.status == JobStatus.CANCELLED])
        }
        
        return stats
    
    def _worker_loop(self, worker_id: int):
        """Main worker loop"""
        self.logger.info(f"Worker {worker_id} started")
        
        while self.running:
            try:
                job = self.job_queue.get_job(timeout=1.0)
                if job is None:
                    continue
                
                self.logger.info(f"Worker {worker_id} processing job {job.id}")
                self._execute_job(job)
                
            except Exception as e:
                self.logger.error(f"Worker {worker_id} error: {e}")
        
        self.logger.info(f"Worker {worker_id} stopped")
    
    def _execute_job(self, job: Job):
        """Execute a single job"""
        try:
            start_time = time.time()
            
            result = job.function(*job.args, **job.kwargs)
            
            if time.time() - start_time > job.timeout:
                raise TimeoutError(f"Job exceeded timeout of {job.timeout} seconds")
            
            self.job_queue.update_job(
                job.id,
                status=JobStatus.COMPLETED,
                completed_at=datetime.now(),
                result=result
            )
            
            self.logger.info(f"Job {job.id} completed successfully")
            
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"Job {job.id} failed: {error_msg}")
            
            if job.retry_count < job.max_retries:
                self.logger.info(f"Retrying job {job.id} (attempt {job.retry_count + 1})")
                
                retry_job = Job(
                    id=f"{job.id}_retry_{job.retry_count + 1}",
                    name=job.name,
                    function=job.function,
                    args=job.args,
                    kwargs=job.kwargs,
                    priority=job.priority,
                    max_retries=job.max_retries,
                    retry_delay=job.retry_delay,
                    timeout=job.timeout,
                    retry_count=job.retry_count + 1
                )
                
                time.sleep(job.retry_delay)
                self.job_queue.add_job(retry_job)
            
            self.job_queue.update_job(
                job.id,
                status=JobStatus.FAILED,
                completed_at=datetime.now(),
                error=error_msg
            )


job_processor = BackgroundJobProcessor()


def init_background_jobs(app):
    """Initialize background job processing for Flask app"""
    
    @app.before_first_request
    def start_job_processor():
        job_processor.start()
    
    @app.teardown_appcontext
    def stop_job_processor(error):
        if error:
            job_processor.stop()
    
    @app.route('/api/jobs/<job_id>/status')
    def get_job_status_api(job_id):
        from flask import jsonify
        status = job_processor.get_job_status(job_id)
        if status:
            return jsonify(status)
        return jsonify({'error': 'Job not found'}), 404
    
    @app.route('/api/jobs/<job_id>/cancel', methods=['POST'])
    def cancel_job_api(job_id):
        from flask import jsonify
        success = job_processor.cancel_job(job_id)
        return jsonify({'success': success})
    
    @app.route('/api/jobs/stats')
    def get_queue_stats_api():
        from flask import jsonify
        return jsonify(job_processor.get_queue_stats())
    
    return job_processor


def submit_property_analysis_job(property_data: Dict, purchase_price: float, estimated_rent: float) -> str:
    """Submit a property analysis job"""
    from .property_analyzer import PropertyAnalyzer
    
    def analyze_property():
        analyzer = PropertyAnalyzer()
        return analyzer.analyze_property_comprehensive(property_data, purchase_price, estimated_rent)
    
    return job_processor.submit_job(
        name="property_analysis",
        function=analyze_property,
        priority=2,
        timeout=120
    )


def submit_batch_property_scan_job(zip_code: str, filters: Dict) -> str:
    """Submit a batch property scanning job"""
    
    def scan_properties():
        import sys
        import os
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))
        from HandMeHome import filter_and_analyze_properties
        
        return filter_and_analyze_properties(
            zip_code,
            filters.get('price_range', (0, 1000000)),
            filters.get('bed_range', (1, 10)),
            filters.get('bath_range', (1, 10)),
            filters.get('min_gross_profit', 0)
        )
    
    return job_processor.submit_job(
        name="batch_property_scan",
        function=scan_properties,
        priority=1,
        timeout=600  # 10 minutes for batch operations
    )


def submit_market_analysis_job(location: str) -> str:
    """Submit a market analysis job"""
    
    def analyze_market():
        return {
            'location': location,
            'median_rent': 2000,
            'median_price': 400000,
            'rent_growth': 0.03,
            'price_growth': 0.05,
            'analysis_date': datetime.now().isoformat()
        }
    
    return job_processor.submit_job(
        name="market_analysis",
        function=analyze_market,
        priority=1,
        timeout=180
    )
