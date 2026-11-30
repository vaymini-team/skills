
param([Parameter(Mandatory)][string]$Cache,[Parameter(Mandatory)][string]$RunSkillRoot,[switch]$Bootstrap)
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
$information=& gh repo view vaymini-team/skills --json nameWithOwner,isPrivate
if($LASTEXITCODE -ne 0){throw 'Cannot verify the skills destination.'}
$verifiedRepo=$information|ConvertFrom-Json
if($verifiedRepo.nameWithOwner -cne 'vaymini-team/skills' -or $verifiedRepo.isPrivate -ne $false){throw 'Expected the approved public skills repository.'}
& $verify -Action Verify | Out-Host
$head=Git-Checked rev-parse HEAD
Git-Checked fetch origin | Out-Host
$old=Git-Checked ls-remote origin refs/heads/skills-prod
if($old){
 $base=($old -split '\s+')[0]
 if(Git-Checked diff --name-only --diff-filter=DMRTUXB $base $head -- ':(glob)skills/*/releases/**' packages){throw 'An existing release was modified or removed.'}
}else{
 if(!$Bootstrap){throw 'Use -Bootstrap only for the initial import.'}
}
foreach($branch in 'skills-dev','skills-test','skills-prod'){
 Git-Checked push origin ($head+':refs/heads/'+$branch) | Out-Host
 $remote=Git-Checked ls-remote --exit-code origin "refs/heads/$branch"
 if(($remote -split '\s+')[0] -ne $head){throw "Remote verification failed for $branch."}
}
& $verify -Action SyncLocal -Cache $Cache -Commit $head -RunSkillRoot $RunSkillRoot | Out-Host
[pscustomobject]@{repository='vaymini-team/skills';commit=$head;public=$true;localCache=$Cache}
