def get_project_by_id(project_id, projects): 
    for project in projects:
        if project["id"] == project_id:
            return project
    return None

LOOKUP_TOOL = {
    "type": "function",
    "function": {
        "name": "get_project_by_id",
        "description": "用作品 ID 查詢作品的詳細說明和連結",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {
                    "type": "string",
                    "description": "作品 ID，例如 excel-report",
                },
            },
            "required": ["project_id"],
        },
    },
}