from typing import List, Optional, Dict, Any, Set
from datetime import datetime, timezone
from app.core.database import get_database
from app.models.workflow import WorkflowModel
from app.schemas.workflow import WorkflowCreate, WorkflowUpdate, WorkflowExecutionResult
from app.services.component_service import ComponentService
from bson import ObjectId
from collections import defaultdict
from app.utils.logger import logger

class WorkflowService:
    def __init__(self):
        self.collection_name = WorkflowModel.collection_name
        self.component_service = ComponentService()
    
    async def create_workflow(self, user_id: str, workflow_data: WorkflowCreate) -> WorkflowModel:
        """Create new workflow."""
        db = await get_database()
        
        workflow = WorkflowModel(
            name=workflow_data.name,
            user_id=user_id,
            nodes=workflow_data.nodes,
            edges=workflow_data.edges,
            description=workflow_data.description
        )
        
        await db[self.collection_name].insert_one(workflow.to_db())
        return workflow.to_dict()
    
    async def get_workflow(self, workflow_id: str) -> Optional[WorkflowModel]:
        """Get workflow by ID."""
        db = await get_database()
        workflow_data = await db[self.collection_name].find_one({"_id": ObjectId(workflow_id)})
        if workflow_data:
            return WorkflowModel.from_db(workflow_data)
        return None
    
    async def get_user_workflows(self, user_id: str) -> List[WorkflowModel]:
        """Get all workflows for a user."""
        db = await get_database()
        cursor = db[self.collection_name].find({"user_id": user_id})
        workflows = []
        async for workflow_data in cursor:
            workflows.append(WorkflowModel.from_db(workflow_data))
        return workflows
    
    async def update_workflow(self, workflow_id: str, workflow_data: WorkflowUpdate) -> Optional[WorkflowModel]:
        """Update workflow."""
        db = await get_database()
        update_data = workflow_data.dict(exclude_unset=True)
        update_data["updated_at"] = datetime.utcnow()
        
        result = await db[self.collection_name].find_one_and_update(
            {"_id": ObjectId(workflow_id)},
            {"$set": update_data},
            return_document=True
        )
        
        if result:
            return WorkflowModel.from_db(result)
        return None
    
    async def delete_workflow(self, workflow_id: str) -> bool:
        """Delete workflow."""
        db = await get_database()
        result = await db[self.collection_name].delete_one({"_id": ObjectId(workflow_id)})
        return result.deleted_count > 0
    
    def _build_adjacency_list(self, workflow: WorkflowModel) -> Dict[str, List[str]]:
        """Build adjacency list from workflow edges."""
        adj_list = defaultdict(list)
        for edge in workflow.edges:
            adj_list[edge.source].append(edge.target)
        return adj_list
    
    def _topological_sort(self, workflow: WorkflowModel) -> List[str]:
        """Perform topological sort on workflow nodes while maintaining original order."""
        adj_list = self._build_adjacency_list(workflow)
        visited = set()
        temp_mark = set()
        order = []
        
        def visit(node_id: str):
            if node_id in temp_mark:
                raise ValueError("Workflow contains a cycle")
            if node_id not in visited:
                temp_mark.add(node_id)
                # Process neighbors in the order they appear in edges
                for neighbor in adj_list[node_id]:
                    visit(neighbor)
                temp_mark.remove(node_id)
                visited.add(node_id)
                order.insert(0, node_id)
        
        # Get nodes in their original order from the workflow
        node_ids = [node.id for node in workflow.nodes]
        
        # Visit nodes in their original order
        for node_id in node_ids:
            if node_id not in visited:
                visit(node_id)
        
        # Reverse the order to maintain original sequence where possible
        final_order = []
        original_positions = {node_id: i for i, node_id in enumerate(node_ids)}
        
        # Group nodes by their dependencies
        no_deps = []
        has_deps = []
        
        for node_id in order:
            if not any(node_id in adj_list[other] for other in node_ids):
                no_deps.append(node_id)
            else:
                has_deps.append(node_id)
        
        # Sort nodes without dependencies by their original position
        no_deps.sort(key=lambda x: original_positions[x])
        
        # Combine the lists
        final_order = no_deps + has_deps
        
        logger.info(f"Original node order: {node_ids}")
        logger.info(f"Topologically sorted order: {final_order}")
        
        return final_order
    
    def _get_node_by_id(self, workflow: WorkflowModel, node_id: str):
        """Get node by ID from workflow."""
        for node in workflow.nodes:
            if node.id == node_id:
                return node
        return None
    
    def _get_node_inputs(self, workflow: WorkflowModel, node_id: str, node_results: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Get inputs for a node from previous node results."""
        inputs = {}
        adj_list = self._build_adjacency_list(workflow)
        
        # Find all incoming edges to this node
        for edge in workflow.edges:
            if edge.target == node_id:
                # Get the source node's output
                source_output = node_results.get(edge.source, {})
                if source_output:
                    inputs.update(source_output)
        
        return inputs
    
    async def execute_workflow(self, workflow_id: str, input_data: Dict[str, Any] = None) -> WorkflowExecutionResult:
        """Execute workflow."""
        workflow = await self.get_workflow(workflow_id)
        if not workflow:
            raise ValueError("Workflow not found")
        
        logger.info(f"Starting workflow execution - ID: {workflow_id}")
        logger.info(f"Input data: {input_data}")
        
        start_time = datetime.utcnow()
        result = {}
        error = None
        
        try:
            # 1. Topologically sort nodes
            sorted_nodes = self._topological_sort(workflow)
            logger.info(f"Execution order: {sorted_nodes}")
            
            # Store results for each node
            node_results = {}
            
            # 2. Execute each node in order
            for node_id in sorted_nodes:
                node = self._get_node_by_id(workflow, node_id)
                if not node:
                    logger.warning(f"Node {node_id} not found in workflow")
                    continue
                
                logger.info(f"\n{'='*50}")
                logger.info(f"Executing node: {node_id} (Type: {node.type})")
                
                # Get inputs for this node
                node_inputs = self._get_node_inputs(workflow, node_id, node_results)
                if input_data and node_id == sorted_nodes[0]:  # First node gets workflow input
                    node_inputs.update(input_data)
                
                logger.info(f"Node inputs: {node_inputs}")
                
                # Find component by type
                components = await self.component_service.get_components()
                matching_components = [c for c in components if c.type == node.type]
                if not matching_components:
                    error_msg = f"No component found with type '{node.type}'"
                    logger.error(error_msg)
                    raise ValueError(error_msg)
                
                component = matching_components[0]
                logger.info(f"Using component: {component.name} (ID: {component.id})")
                
                # Add node data to inputs
                if node.data:
                    node_inputs.update(node.data)
                
                # Execute the component
                try:
                    logger.info(f"Executing component: {component.name} (ID: {component.id})")  
                    logger.info(f"Node inputs: {node_inputs}")
                    component_result = await self.component_service.execute_component(
                        component.id,
                        node_inputs
                    )
                    
                    if component_result.error:
                        error_msg = f"Error in node {node_id}: {component_result.error}"
                        logger.error(error_msg)
                        raise ValueError(error_msg)
                    
                    # Store the results
                    node_results[node_id] = component_result.outputs
                    logger.info(f"Node outputs: {component_result.outputs}")
                    logger.info(f"Execution time: {component_result.execution_time:.2f}s")
                    logger.info(f"Node results: {node_results}")
                    
                except Exception as e:
                    error_msg = f"Error executing node {node_id}: {str(e)}"
                    logger.error(error_msg)
                    raise ValueError(error_msg)
            
            # 3. Return the final node's output as the workflow result
            if sorted_nodes:
                result = node_results[sorted_nodes[-1]]
                logger.info(f"\n{'='*50}")
                logger.info("Workflow execution completed successfully")
                logger.info(f"Final result: {result}")
            
        except Exception as e:
            error = str(e)
            logger.error(f"Workflow execution failed: {error}")
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        logger.info(f"Total execution time: {execution_time:.2f}s")
        
        return WorkflowExecutionResult(
            workflow_id=workflow_id,
            status="completed" if not error else "failed",
            result=result,
            error=error,
            execution_time=execution_time
        )
