
param([Parameter(Mandatory)][string]$Cache,[switch]$Bootstrap)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$verify=Join-Path $PSScriptRoot 'skills-release.ps1'
Set-Location -LiteralPath $root
function Git-Checked {
 $result=& git @args
 if($LASTEXITCODE -ne 0){throw "Git failed: $($args -join ' ')"}
 $result
}
if((Git-Checked branch --show-current) -ne 'skills-dev' -or (Git-Checked status --porcelain=v1)){throw 'Commit the release on a clean skills-dev checkout.'}
if((Git-Checked remote get-url origin) -cne 'https://github.com/vaymini-team/skills.git'){throw 'Unexpected release origin.'}
$private=& gh repo view vaymini-team/skills --json isPrivate --jq .isPrivate
if($LASTEXITCODE -ne 0 -or $private -ne 'true'){throw 'The destination was not verified private.'}
& $verify -Action Verify | Out-Host
$head=Git-Checked rev-parse HEAD
Git-Checked fetch origin | Out-Host
$old=Git-Checked ls-remote origin refs/heads/skills-prod
if($old){
 $base=($old -split '\s+')[0]
 if(Git-Checked diff --name-only --diff-filter=DMRTUXB $base $head -- skills packages){throw 'An existing release was modified or removed.'}
}else{
 if(!$Bootstrap){throw 'Use -Bootstrap only for the initial import.'}
}
foreach($branch in 'skills-dev','skills-test','skills-prod'){
 Git-Checked push origin ($head+':refs/heads/'+$branch) | Out-Host
 $remote=Git-Checked ls-remote --exit-code origin "refs/heads/$branch"
 if(($remote -split '\s+')[0] -ne $head){throw "Remote verification failed for $branch."}
}
& $verify -Action SyncLocal -Cache $Cache | Out-Host
[pscustomobject]@{repository='vaymini-team/skills';commit=$head;private=$true;localCache=$Cache}

