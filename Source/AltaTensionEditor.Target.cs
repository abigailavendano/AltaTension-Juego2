using UnrealBuildTool;

public class AltaTensionEditorTarget : TargetRules
{
	public AltaTensionEditorTarget(TargetInfo Target) : base(Target)
	{
		Type = TargetType.Editor;
		DefaultBuildSettings = BuildSettingsVersion.Latest;
		IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
		ExtraModuleNames.Add("AltaTension");
	}
}
