#include "VoltajeComponent.h"
#include "FuenteEnergia.h"

#include "Components/PrimitiveComponent.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "GameFramework/DamageType.h"
#include "Kismet/GameplayStatics.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"

UVoltajeComponent::UVoltajeComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
}

void UVoltajeComponent::BeginPlay()
{
	Super::BeginPlay();
	Energia = EnergiaMax;
	NotificarEnergia();
}

void UVoltajeComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);

	if (!bDrenando)
	{
		return;
	}

	AFuenteEnergia* Fuente = FuenteActual.Get();
	const bool bFuenteValida = Fuente && Fuente->TieneEnergia() &&
		FVector::Dist(Fuente->GetActorLocation(), GetOwner()->GetActorLocation()) <= RadioDrenado;

	if (!bFuenteValida)
	{
		AFuenteEnergia* Nueva = BuscarFuenteCercana();
		if (Nueva != Fuente)
		{
			FuenteActual = Nueva;
			Fuente = Nueva;
			OnDrenadoCambio.Broadcast(Fuente != nullptr, Fuente);
		}
	}

	if (Fuente && Energia < EnergiaMax)
	{
		const float Pedido = FMath::Min(VelocidadDrenado * DeltaTime, EnergiaMax - Energia);
		AgregarEnergia(Fuente->Drenar(Pedido));
	}
}

bool UVoltajeComponent::ConsumirEnergia(float Cantidad)
{
	if (Cantidad > Energia)
	{
		return false;
	}
	Energia -= Cantidad;
	NotificarEnergia();
	return true;
}

void UVoltajeComponent::AgregarEnergia(float Cantidad)
{
	if (Cantidad <= 0.f)
	{
		return;
	}
	Energia = FMath::Min(EnergiaMax, Energia + Cantidad);
	NotificarEnergia();
}

void UVoltajeComponent::NotificarEnergia()
{
	OnEnergiaCambio.Broadcast(Energia, EnergiaMax);
}

AController* UVoltajeComponent::GetControladorDueno() const
{
	const APawn* Pawn = Cast<APawn>(GetOwner());
	return Pawn ? Pawn->GetController() : nullptr;
}

bool UVoltajeComponent::DispararRayo(const FVector& Desde, const FVector& Objetivo)
{
	UWorld* World = GetWorld();
	if (!World)
	{
		return false;
	}

	const float Ahora = World->GetTimeSeconds();
	if (Ahora - TiempoUltimoRayo < CadenciaRayo || !ConsumirEnergia(CostoReal(CostoRayo)))
	{
		return false;
	}
	TiempoUltimoRayo = Ahora;

	const FVector Direccion = (Objetivo - Desde).GetSafeNormal();
	const FVector Fin = Desde + Direccion * AlcanceRayo;

	FCollisionQueryParams Params(SCENE_QUERY_STAT(RayoVoltaje), true, GetOwner());
	FHitResult Hit;
	const bool bGolpe = World->LineTraceSingleByChannel(Hit, Desde, Fin, ECC_Visibility, Params);
	const FVector PuntoFinal = bGolpe ? Hit.ImpactPoint : Fin;

	if (bGolpe)
	{
		if (AActor* Golpeado = Hit.GetActor())
		{
			UGameplayStatics::ApplyPointDamage(Golpeado, DanoRayo, Direccion, Hit,
				GetControladorDueno(), GetOwner(), UDamageType::StaticClass());
		}

		UPrimitiveComponent* Comp = Hit.GetComponent();
		if (Comp && Comp->IsSimulatingPhysics())
		{
			Comp->AddImpulseAtLocation(Direccion * ImpulsoRayo, Hit.ImpactPoint);
		}

		if (EfectoImpacto)
		{
			UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, EfectoImpacto, Hit.ImpactPoint, Hit.ImpactNormal.Rotation());
		}
	}

	if (EfectoRayo)
	{
		if (UNiagaraComponent* Rayo = UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, EfectoRayo, Desde))
		{
			Rayo->SetVariableVec3(FName(TEXT("FinRayo")), PuntoFinal);
		}
	}

	return true;
}

bool UVoltajeComponent::OndaExpansiva()
{
	UWorld* World = GetWorld();
	AActor* Dueno = GetOwner();
	if (!World || !Dueno || !ConsumirEnergia(CostoReal(CostoOnda)))
	{
		return false;
	}

	const FVector Centro = Dueno->GetActorLocation();

	TArray<FOverlapResult> Encontrados;
	FCollisionQueryParams Params(SCENE_QUERY_STAT(OndaVoltaje), false, Dueno);
	World->OverlapMultiByObjectType(Encontrados, Centro, FQuat::Identity,
		FCollisionObjectQueryParams(FCollisionObjectQueryParams::AllDynamicObjects),
		FCollisionShape::MakeSphere(RadioOnda), Params);

	TSet<AActor*> Lanzados;
	for (const FOverlapResult& Res : Encontrados)
	{
		UPrimitiveComponent* Comp = Res.GetComponent();
		if (Comp && Comp->IsSimulatingPhysics())
		{
			Comp->AddRadialImpulse(Centro, RadioOnda, FuerzaOnda, RIF_Linear, true);
		}

		ACharacter* Personaje = Cast<ACharacter>(Res.GetActor());
		if (Personaje && !Lanzados.Contains(Personaje))
		{
			Lanzados.Add(Personaje);
			const FVector Hacia = (Personaje->GetActorLocation() - Centro).GetSafeNormal2D();
			Personaje->LaunchCharacter(Hacia * FuerzaOnda * 0.6f + FVector::UpVector * FuerzaOnda * 0.3f, true, true);
		}
	}

	UGameplayStatics::ApplyRadialDamage(this, DanoOnda, Centro, RadioOnda, UDamageType::StaticClass(),
		TArray<AActor*>{ Dueno }, Dueno, GetControladorDueno(), true);

	if (EfectoOnda)
	{
		UNiagaraFunctionLibrary::SpawnSystemAtLocation(World, EfectoOnda, Centro);
	}

	return true;
}

void UVoltajeComponent::EmpezarDrenar()
{
	if (bDrenando)
	{
		return;
	}
	bDrenando = true;
	FuenteActual = BuscarFuenteCercana();
	OnDrenadoCambio.Broadcast(FuenteActual.IsValid(), FuenteActual.Get());
}

void UVoltajeComponent::DetenerDrenar()
{
	if (!bDrenando)
	{
		return;
	}
	bDrenando = false;
	FuenteActual.Reset();
	OnDrenadoCambio.Broadcast(false, nullptr);
}

AFuenteEnergia* UVoltajeComponent::BuscarFuenteCercana() const
{
	const AActor* Dueno = GetOwner();
	UWorld* World = GetWorld();
	if (!Dueno || !World)
	{
		return nullptr;
	}

	// Para el prototipo basta con recorrer todas; con la ciudad completa
	// conviene cambiarlo por un overlap con un canal de colisión propio.
	AFuenteEnergia* Mejor = nullptr;
	float MejorDistSq = FMath::Square(RadioDrenado);
	for (TActorIterator<AFuenteEnergia> It(World); It; ++It)
	{
		if (!It->TieneEnergia())
		{
			continue;
		}
		const float DistSq = FVector::DistSquared(It->GetActorLocation(), Dueno->GetActorLocation());
		if (DistSq <= MejorDistSq)
		{
			MejorDistSq = DistSq;
			Mejor = *It;
		}
	}
	return Mejor;
}
