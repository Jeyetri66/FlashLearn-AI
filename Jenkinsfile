
pipeline {
    agent any

    stages {

        stage('Checkout') {
            steps {
                echo 'Getting FlashLearn AI source code'
                checkout scm
            }
        }

        stage('Check Python') {
            steps {
                bat 'python --version'
            }
        }

        stage('Install Dependencies') {
            steps {
                bat 'python -m pip install -r requirements.txt'
            }
        }

        stage('Python Syntax Check') {
            steps {
                bat 'python -m compileall -q .'
            }
        }

        stage('Run Tests') {
            steps {
                bat 'python -m unittest discover -s tests -v'
            }
        }
    }

    post {
        success {
            echo 'FlashLearn AI pipeline completed successfully!'
        }

        failure {
            echo 'FlashLearn AI pipeline failed. Check the console output.'
        }
    }
}
