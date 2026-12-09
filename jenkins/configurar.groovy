// Configuración de Jenkins como código: credencial Secret file + job del pipeline
import com.cloudbees.plugins.credentials.CredentialsScope
import com.cloudbees.plugins.credentials.SecretBytes
import com.cloudbees.plugins.credentials.SystemCredentialsProvider
import com.cloudbees.plugins.credentials.domains.Domain
import org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl
import jenkins.model.Jenkins

def store = SystemCredentialsProvider.getInstance().getStore()
store.getCredentials(Domain.global()).findAll { it.id == 'inventario-env' }.each {
    store.removeCredentials(Domain.global(), it)
}
def envFile = new File('/tmp/env-proyecto')
store.addCredentials(Domain.global(), new FileCredentialsImpl(CredentialsScope.GLOBAL, 'inventario-env',
        'Archivo .env del proyecto (credenciales)', '.env', SecretBytes.fromBytes(envFile.bytes)))
envFile.delete()
println 'Credencial inventario-env creada (Secret file)'

def jenkins = Jenkins.get()
jenkins.getItem('inventario-red-pipeline')?.delete()
new File('/tmp/job.xml').withInputStream { jenkins.createProjectFromXML('inventario-red-pipeline', it) }
println 'Job inventario-red-pipeline creado (Pipeline script from SCM)'
