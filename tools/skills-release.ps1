
param([ValidateSet('Verify','SyncLocal','Resolve')][string]$Action='Verify',[string]$Commit,[string]$Skill,[string]$Version,[string]$Cache,[string]$RunSkillRoot)
$ErrorActionPreference='Stop'
$root=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$repo='vaymini-team/skills'
function Hash-File($File){(Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()}
function Read-Pinned($Relative){
 $response=& gh api -H 'Accept: application/vnd.github.raw+json' "repos/$repo/contents/$Relative" --method GET -f "ref=$Commit"
 if($LASTEXITCODE -ne 0){throw "Pinned GitHub read failed for $Relative"}
 $response -join [Environment]::NewLine
}
if($Action -eq 'Resolve'){
 if($Commit -notmatch '^[0-9a-f]{40}$' -or !$Skill -or !$Version){throw 'Supply an approved full commit SHA, skill and exact version.'}
 $index=Read-Pinned 'RELEASES.json'|ConvertFrom-Json
 $manifest=Read-Pinned 'SHA256SUMS'
}else{
 $index=Get-Content -LiteralPath "$root/RELEASES.json" -Raw|ConvertFrom-Json
 $manifest=[IO.File]::ReadAllText("$root/SHA256SUMS")
}
if($index.repository -ne $repo -or ($index.visibility -ne 'public' -and ($Action -ne 'Resolve' -or $index.visibility -ne 'private'))){throw 'Unexpected release index scope.'}
$checksums=@{}
foreach($line in $manifest -split '\r?\n'){
 if(!$line){continue}
 if($line -notmatch '^([0-9a-f]{64})  ([A-Za-z0-9_. /-]+)$'){throw 'Invalid SHA256SUMS entry.'}
 $hash=$Matches[1]; $relative=$Matches[2]
 if($relative -match '^/|//|(^|/)\.\.?(/|$)' -or $checksums.ContainsKey($relative)){throw "Invalid checksum path $relative"}
 $checksums[$relative]=$hash
 if($Action -ne 'Resolve' -and (Hash-File (Join-Path $root $relative)) -ne $hash){throw "Checksum mismatch: $relative"}
}
$releases=@($index.releases)
if(!$releases.Count){throw 'No releases indexed.'}
$seen=@{}
foreach($release in $releases){
 $key="$($release.skill_id)@$($release.version)"
 $entry="skills/$($release.skill_id)/releases/$($release.version)/SKILL.md"
 if($seen.ContainsKey($key) -or $release.skill_id -notmatch '^[a-z0-9-]+$' -or $release.version -notmatch '^\d+\.\d+\.\d+$' -or
    $release.entrypoint -ne $entry -or !$checksums[$entry] -or $release.package_path -notmatch '^packages/[a-z0-9.-]+\.zip$' -or
    $release.package_sha256 -notmatch '^[0-9a-f]{64}$' -or $checksums[$release.package_path] -ne $release.package_sha256){throw "Invalid indexed release $key"}
 $seen[$key]=$release
}
if($Action -eq 'Resolve'){
 $release=$seen["$Skill@$Version"]
 if(!$release){throw 'The approved release is missing at the pinned commit.'}
 [pscustomobject]@{commit=$Commit;source="https://github.com/$repo/blob/$Commit/$($release.entrypoint)";package="https://github.com/$repo/blob/$Commit/$($release.package_path)";sha256=$release.package_sha256}
 return
}
if($Action -eq 'SyncLocal'){
 if(!$Cache -or !(Test-Path -LiteralPath $Cache -PathType Container)){throw 'Supply an existing package cache directory.'}
 $cacheRoot=(Resolve-Path -LiteralPath $Cache).Path
 foreach($release in $releases){
  $name=Split-Path -Leaf $release.package_path
  $destination=Join-Path $cacheRoot $name
  if(Test-Path -LiteralPath $destination){
   if((Hash-File $destination) -ne $release.package_sha256){throw "Existing archive with different bytes: $name"}
   continue
  }
  $temp=Join-Path $cacheRoot ('.incoming-'+[guid]::NewGuid())
  try{
   Copy-Item -LiteralPath (Join-Path $root $release.package_path) -Destination $temp
   if((Hash-File $temp) -ne $release.package_sha256){throw "Package copy verification failed: $name"}
   [IO.File]::Move($temp,$destination)
  }finally{if(Test-Path -LiteralPath $temp){Remove-Item -LiteralPath $temp}}
 }
 if($RunSkillRoot){
  if($Commit -notmatch '^[0-9a-f]{40}$'){throw 'Supply the verified publication commit.'}
  $run=(Resolve-Path -LiteralPath $RunSkillRoot).Path
  $release=@($releases|Where-Object skill_id -eq 'end-to-end-implementation'|Sort-Object {[version]$_.version} -Descending)[0]
  $manifest=$checksums[('skills/{0}/releases/{1}/MANIFEST.json' -f $release.skill_id,$release.version)]
  if(!$manifest){throw 'The approved Developer manifest is not checksummed.'}
  $dir=Join-Path (Split-Path -Parent $run) '.agent-notifier-skill-cache'
  if(!(Test-Path -LiteralPath $dir)){New-Item -ItemType Directory -Path $dir|Out-Null}
  if((Get-Item -LiteralPath $dir).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'Redirected Developer cache.'}
  $target=Join-Path $dir 'approved-developer-skill.json'
  if((Test-Path -LiteralPath $target) -and ((Get-Item -LiteralPath $target).Attributes -band [IO.FileAttributes]::ReparsePoint)){throw 'Redirected Developer pin.'}
  $pin=[ordered]@{repository=$repo;skill_id=$release.skill_id;version=$release.version;manifest_sha256=$manifest;github_commit=$Commit}
  $temporary=Join-Path $dir ('.pin-'+[guid]::NewGuid())
  try{
   [IO.File]::WriteAllText($temporary,($pin|ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
   if(Test-Path -LiteralPath $target){
    $backup=$temporary+'.old'
    try{[IO.File]::Replace($temporary,$target,$backup)}finally{if(Test-Path -LiteralPath $backup){Remove-Item -LiteralPath $backup}}
   }else{[IO.File]::Move($temporary,$target)}
  }finally{if(Test-Path -LiteralPath $temporary){Remove-Item -LiteralPath $temporary}}
 }
}
[pscustomobject]@{files=$checksums.Count;packages=$releases.Count;verified=$true;action=$Action}
