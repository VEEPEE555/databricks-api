// CI/CD pipeline: run tests, build + push the single container image, deploy
// to ARO via Helm.
//
// Assumes a Linux Jenkins agent with python3, docker, the OpenShift CLI
// (oc), and helm available. Adjust `agent` below (e.g.
// `agent { label 'docker-oc-helm' }`) to match your Jenkins setup.
//
// Expects these Jenkins credentials to exist - create them and update the
// IDs below to match your Jenkins instance:
//   - REGISTRY_CREDENTIALS_ID   (Username with password) - registry login (e.g. ACR)
//   - ARO_TOKEN_CREDENTIALS_ID  (Secret text)             - `oc login` / helm service account token
//
// Fill in the environment block below for your registry. ENVIRONMENT
// selects which deployment/values-<env>.yaml file and namespace to deploy
// to - wire it up as a build parameter (choice: dev/int/uat/prod) if this
// job targets more than one environment.

pipeline {
    agent any

    parameters {
        choice(name: 'ENVIRONMENT', choices: ['dev', 'int', 'uat', 'prod'], description: 'Target environment (selects deployment/values-<env>.yaml)')
    }

    environment {
        REGISTRY       = 'myregistry.azurecr.io'
        ARO_API_SERVER = 'https://api.<cluster>.<region>.aroapp.io:6443'
        IMAGE_TAG      = "${env.GIT_COMMIT ? env.GIT_COMMIT.take(8) : env.BUILD_NUMBER}"
        IMAGE          = "${REGISTRY}/mco-databricks-api:${IMAGE_TAG}"
    }

    stages {
        stage('Test') {
            steps {
                sh '''
                    python3 -m venv .venv
                    . .venv/bin/activate
                    pip install --quiet -r requirements/dev.txt
                    DATABRICKS_HOST=https://example.azuredatabricks.net pytest -q
                '''
            }
        }

        stage('Build image') {
            steps {
                sh "docker build -t ${IMAGE} ."
            }
        }

        stage('Push image') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'REGISTRY_CREDENTIALS_ID',
                    usernameVariable: 'REGISTRY_USER',
                    passwordVariable: 'REGISTRY_PASS'
                )]) {
                    sh '''
                        echo "$REGISTRY_PASS" | docker login "$REGISTRY" -u "$REGISTRY_USER" --password-stdin
                        docker push "$IMAGE"
                    '''
                }
            }
        }

        stage('Deploy to ARO') {
            steps {
                withCredentials([string(
                    credentialsId: 'ARO_TOKEN_CREDENTIALS_ID',
                    variable: 'ARO_TOKEN'
                )]) {
                    sh '''
                        oc login "$ARO_API_SERVER" --token="$ARO_TOKEN"

                        helm upgrade --install mco-databricks-api deployment/ \
                            -f "deployment/values-${ENVIRONMENT}.yaml" \
                            --set image.tag="${IMAGE_TAG}" \
                            --namespace "mco-databricks-api-${ENVIRONMENT}" \
                            --create-namespace
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker logout "$REGISTRY" || true'
        }
    }
}
