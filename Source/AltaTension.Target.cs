using UnrealBuildTool;

public class AltaTensionTarget : TargetRules
{
	public AltaTensionTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Game;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("AltaTension");
	}
}
