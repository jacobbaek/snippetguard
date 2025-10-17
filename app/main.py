from fastapi import FastAPI, Request
from pydantic import BaseModel
from typing import Any, Dict, Optional

app = FastAPI()

# block list at the AKS App Routing
BLOCKLIST_WORDS = {
    "load_module", "lua_package", "_by_lua",
    "location", "root", "proxy_pass", "serviceaccount",
    "{", "}", "'"
}

# annotation keys to check for snippets
SNIPPET_ANNOTATION_KEYS = {
    "nginx.ingress.kubernetes.io/configuration-snippet",
    "nginx.ingress.kubernetes.io/server-snippet",
    "nginx.ingress.kubernetes.io/location-snippet",
    "nginx.org/server-snippets",
    "nginx.org/location-snippets",
}

# ingressClass to check(To apply to all ingressclasses, set it to none)
TARGET_INGRESS_CLASSES = {"webapprouting.kubernetes.azure.com"}

class AdmissionReviewRequest(BaseModel):
    apiVersion: str
    kind: str
    request: Dict[str, Any]

@app.get("/healthz")
def healthz():
    return {"status": "ok"}

@app.post("/validate")
async def validate(req: Request):
    body: AdmissionReviewRequest = AdmissionReviewRequest(**(await req.json()))
    uid = body.request.get("uid")
    obj: Dict[str, Any] = body.request.get("object", {})
    old_obj: Optional[Dict[str, Any]] = body.request.get("oldObject", None)

    # Ingress object
    metadata = obj.get("metadata", {})
    annotations: Dict[str, str] = (metadata.get("annotations") or {})
    spec = obj.get("spec", {})
    ingress_class = spec.get("ingressClassName")

    # checking target
    if TARGET_INGRESS_CLASSES and ingress_class not in TARGET_INGRESS_CLASSES:
        return _allow(uid, "Non-target ingressClass; skipping validation.")

    # snippet keys
    offending: Dict[str, str] = {}
    for k, v in annotations.items():
        if k in SNIPPET_ANNOTATION_KEYS:
            vv = (v or "")
            for bad in BLOCKLIST_WORDS:
                if bad in vv:
                    offending[k] = vv
                    break

    if offending:
        reason = (
            "Blocked snippet annotation(s) detected. AKS App Routing blocks certain "
            "words/special chars in snippet annotations (load_module, lua_package, _by_lua, "
            "location, root, proxy_pass, serviceaccount, {, }, '). "
            "Please remove or refactor the snippet. "
            "Ingress would otherwise be skipped by the controller."
        )
        return _deny(uid, reason)

    if any(k in SNIPPET_ANNOTATION_KEYS for k in annotations):
        # if need to log for auditing, you can leave log here.
        pass

    return _allow(uid, "OK")

def _allow(uid: str, message: str):
    return {
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "response": {
            "uid": uid,
            "allowed": True,
            "status": {"code": 200, "message": message}
        }
    }

def _deny(uid: str, message: str):
    return {
        "apiVersion": "admission.k8s.io/v1",
        "kind": "AdmissionReview",
        "response": {
            "uid": uid,
            "allowed": False,
            "status": {"code": 400, "message": message}
        }
    }
