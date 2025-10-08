#!/usr/bin/env python3
"""
Run Manager for PDF Chunker

This module manages different processing runs, organizing each run into separate folders
with input and chunk directories for better organization and tracking.
"""

import os
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any
import json


class RunManager:
    """Manages processing runs with organized folder structure"""
    
    def __init__(self, runs_base_dir: str = "runs"):
        """
        Initialize RunManager
        
        Args:
            runs_base_dir: Base directory for all runs
        """
        self.runs_base_dir = Path(runs_base_dir)
        self.current_run_id = None
        self.current_run_path = None
        
        # Ensure runs directory exists
        self.runs_base_dir.mkdir(exist_ok=True)
    
    def create_new_run(self, source_pdf_path: str, description: str = "") -> str:
        """
        Create a new run with organized folder structure
        
        Args:
            source_pdf_path: Path to the source PDF file
            description: Optional description for the run
            
        Returns:
            run_id: The ID of the created run
        """
        # Generate run ID based on simple counter
        run_number = self._get_next_run_number()
        run_id = f"run_{run_number}"
        
        # Create run directory structure
        self.current_run_path = self.runs_base_dir / run_id
        self.current_run_path.mkdir(exist_ok=True)
        
        # Create subdirectories
        input_dir = self.current_run_path / "input"
        chunks_dir = self.current_run_path / "chunks"
        logs_dir = self.current_run_path / "logs"
        
        input_dir.mkdir(exist_ok=True)
        chunks_dir.mkdir(exist_ok=True)
        logs_dir.mkdir(exist_ok=True)
        
        # Copy source PDF to input directory
        source_path = Path(source_pdf_path)
        input_pdf_path = input_dir / source_path.name
        
        if source_path.exists():
            shutil.copy2(source_path, input_pdf_path)
        else:
            raise FileNotFoundError(f"Source PDF not found: {source_pdf_path}")
        
        # Create run metadata
        metadata = {
            "run_id": run_id,
            "created_at": datetime.now().isoformat(),
            "source_pdf": str(source_pdf_path),
            "input_pdf": str(input_pdf_path),
            "description": description,
            "status": "created",
            "total_chunks": 0,
            "processing_time": None,
            "chunks_file": None
        }
        
        # Save metadata
        metadata_path = self.current_run_path / "run_metadata.json"
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        self.current_run_id = run_id
        
        print(f"Created new run: {run_id}")
        print(f"Run directory: {self.current_run_path}")
        print(f"Input PDF: {input_pdf_path}")
        
        return run_id
    
    def get_current_run_path(self) -> Optional[Path]:
        """Get the current run directory path"""
        return self.current_run_path
    
    def get_input_pdf_path(self) -> Optional[Path]:
        """Get the input PDF path for current run"""
        if self.current_run_path:
            input_dir = self.current_run_path / "input"
            pdf_files = list(input_dir.glob("*.pdf"))
            return pdf_files[0] if pdf_files else None
        return None
    
    def get_chunks_dir(self) -> Optional[Path]:
        """Get the chunks directory for current run"""
        if self.current_run_path:
            return self.current_run_path / "chunks"
        return None
    
    def save_chunks(self, chunks_data: Dict[str, Any], filename: str = "chunks.json") -> str:
        """
        Save chunks data to the current run's chunks directory
        
        Args:
            chunks_data: The chunks data to save
            filename: Name of the chunks file
            
        Returns:
            Path to the saved chunks file
        """
        if not self.current_run_path:
            raise RuntimeError("No active run. Create a run first.")
        
        chunks_dir = self.get_chunks_dir()
        chunks_file_path = chunks_dir / filename
        
        with open(chunks_file_path, 'w', encoding='utf-8') as f:
            json.dump(chunks_data, f, indent=2, ensure_ascii=False)
        
        # Update metadata
        self._update_run_metadata({
            "chunks_file": str(chunks_file_path),
            "total_chunks": chunks_data.get("total_chunks", len(chunks_data.get("chunks", []))),
            "status": "completed"
        })
        
        print(f"Chunks saved to: {chunks_file_path}")
        return str(chunks_file_path)
    
    def update_run_status(self, status: str, processing_time: float = None):
        """
        Update the current run's status
        
        Args:
            status: New status (created, processing, completed, failed)
            processing_time: Processing time in seconds
        """
        if not self.current_run_path:
            return
        
        metadata_updates = {"status": status}
        if processing_time is not None:
            metadata_updates["processing_time"] = processing_time
        
        self._update_run_metadata(metadata_updates)
    
    def _update_run_metadata(self, updates: Dict[str, Any]):
        """Update run metadata file"""
        metadata_path = self.current_run_path / "run_metadata.json"
        
        if metadata_path.exists():
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
        else:
            metadata = {}
        
        metadata.update(updates)
        
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
    
    def _get_next_run_number(self) -> int:
        """Get the next run number based on existing runs"""
        if not self.runs_base_dir.exists():
            return 1
        
        existing_runs = [d.name for d in self.runs_base_dir.iterdir() if d.is_dir()]
        run_numbers = []
        
        for run_name in existing_runs:
            if run_name.startswith("run_"):
                try:
                    # Extract number from "run_N" format
                    number_part = run_name.split("_")[1]
                    run_numbers.append(int(number_part))
                except (IndexError, ValueError):
                    continue
        
        return max(run_numbers, default=0) + 1
    
    def list_runs(self) -> list:
        """List all available runs"""
        if not self.runs_base_dir.exists():
            return []
        
        runs = []
        for run_dir in self.runs_base_dir.iterdir():
            if run_dir.is_dir():
                metadata_path = run_dir / "run_metadata.json"
                if metadata_path.exists():
                    with open(metadata_path, 'r', encoding='utf-8') as f:
                        metadata = json.load(f)
                    runs.append(metadata)
                else:
                    # Fallback for runs without metadata
                    runs.append({
                        "run_id": run_dir.name,
                        "status": "unknown",
                        "created_at": datetime.fromtimestamp(run_dir.stat().st_ctime).isoformat()
                    })
        
        # Sort by creation time (newest first)
        runs.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return runs
    
    def get_run_info(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific run"""
        run_path = self.runs_base_dir / run_id
        metadata_path = run_path / "run_metadata.json"
        
        if metadata_path.exists():
            with open(metadata_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        
        return None
    
    def cleanup_old_runs(self, keep_last_n: int = 10):
        """Clean up old runs, keeping only the last N runs"""
        runs = self.list_runs()
        
        if len(runs) <= keep_last_n:
            return
        
        runs_to_delete = runs[keep_last_n:]
        
        for run_info in runs_to_delete:
            run_path = self.runs_base_dir / run_info["run_id"]
            if run_path.exists():
                shutil.rmtree(run_path)
                print(f"Deleted old run: {run_info['run_id']}")


def print_run_summary(runs: list):
    """Print a summary of available runs"""
    if not runs:
        print("No runs found.")
        return
    
    print(f"\n=== Available Runs ({len(runs)} total) ===")
    for run in runs:
        status_emoji = {
            "created": "🆕",
            "processing": "⚙️",
            "completed": "✅",
            "failed": "❌",
            "unknown": "❓"
        }.get(run.get("status", "unknown"), "❓")
        
        print(f"{status_emoji} {run['run_id']}")
        print(f"   Status: {run.get('status', 'unknown')}")
        print(f"   Created: {run.get('created_at', 'unknown')}")
        print(f"   Chunks: {run.get('total_chunks', 'N/A')}")
        if run.get('processing_time'):
            print(f"   Time: {run['processing_time']:.2f}s")
        print()


if __name__ == "__main__":
    # Demo the run manager
    manager = RunManager()
    
    print("=== Run Manager Demo ===")
    
    # List existing runs
    runs = manager.list_runs()
    print_run_summary(runs)
    
    print("Run Manager ready!")
