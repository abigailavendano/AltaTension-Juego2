#include "FuenteEnergia.h"
#include "Components/StaticMeshComponent.h"

AFuenteEnergia::AFuenteEnergia()
{
	PrimaryActorTick.bCanEverTick = true;
	PrimaryActorTick.TickInterval = 0.25f; // no hace falta cada frame

	Malla = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Malla"));
	SetRootComponent(Malla);
}

void AFuenteEnergia::BeginPlay()
{
	Super::BeginPlay();
	Energia = EnergiaMax;
}

void AFuenteEnergia::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (Regeneracion > 0.f && Energia < EnergiaMax)
	{
		Energia = FMath::Min(EnergiaMax, Energia + Regeneracion * DeltaSeconds);
	}
}

float AFuenteEnergia::Drenar(float Cantidad)
{
	if (Cantidad <= 0.f || !TieneEnergia())
	{
		return 0.f;
	}

	const float Sacado = FMath::Min(Cantidad, Energia);
	Energia -= Sacado;

	AlSerDrenada(GetPorcentaje());
	if (!TieneEnergia())
	{
		AlAgotarse();
	}
	return Sacado;
}
