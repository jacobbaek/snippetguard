# Snippet Guard
There are limitations when using AKS app routing. but validation is not performed when creating resources.
This is kubernetes admission webhook service for pre-validating ingress annotation. 

## AKS App Routing limitation
https://learn.microsoft.com/en-us/azure/aks/app-routing#limitations

### Blocked keyword
- `load_module`
- `lua_package`
- `_by_lua`
- `location`
- `root`
- `proxy_pass`
- `serviceaccount`

### Blocked special characters
- `{`
- `}`
- `'`

## build and deploy

### 1. Build container image

```bash
docker build -t your-registry/snippetguard:0.0.1 .
docker push your-registry/snippetguard:0.0.1
```

### 2. Create TLS certificate 
using cert-manager 
before deploy snippetguard, install cert-manager in your cluster.
https://cert-manager.io/docs/installation/

### 3. Deploy Kubernetes resource

```bash
# should set the image path at the deployment.yaml
kubectl apply -f deploy/deployment.yaml
```

### 4. ValidatingAdmissionWebhook
You can find the below validatingwebhookconfiguration.
```
$ kubectl get validatingwebhookconfiguration/snippet-guard.webhook
NAME                    WEBHOOKS   AGE
snippet-guard.webhook   1          58m
```

## example and testing

### Blocked examples

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: blocked-ingress
  annotations:
    nginx.ingress.kubernetes.io/configuration-snippet: |
      location /api {
        proxy_pass http://backend;
      }
spec:
  ingressClassName: webapprouting.kubernetes.azure.com
  # ...
```

blocked by `location` and `proxy_pass`.
Another one.

```bash
kubectl apply -f deploy/sampleingress.yaml
```