#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "FuenteEnergia.generated.h"

class UStaticMeshComponent;

/**
 * Cualquier cosa de la ciudad de la que el jugador puede absorber energía:
 * postes de electricidad, transformadores, rótulos de neón, carros, cajeros...
 * Crea un Blueprint hijo por cada tipo y asígnale su malla.
 */
UCLASS()
class ALTATENSION_API AFuenteEnergia : public AActor
{
	GENERATED_BODY()

public:
	AFuenteEnergia();

	virtual void Tick(float DeltaSeconds) override;

	/** Quita hasta Cantidad de energía y devuelve lo que realmente se pudo sacar. */
	UFUNCTION(BlueprintCallable, Category = "Energia")
	float Drenar(float Cantidad);

	UFUNCTION(BlueprintPure, Category = "Energia")
	bool TieneEnergia() const { return Energia > KINDA_SMALL_NUMBER; }

	UFUNCTION(BlueprintPure, Category = "Energia")
	float GetPorcentaje() const { return EnergiaMax > 0.f ? Energia / EnergiaMax : 0.f; }

protected:
	virtual void BeginPlay() override;

	/** Para efectos: luces que parpadean, chispas, sonido de zumbido que baja... */
	UFUNCTION(BlueprintImplementableEvent, Category = "Energia")
	void AlSerDrenada(float Porcentaje);

	/** Para efectos: la luz se apaga, el rótulo se funde. */
	UFUNCTION(BlueprintImplementableEvent, Category = "Energia")
	void AlAgotarse();

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Energia")
	TObjectPtr<UStaticMeshComponent> Malla;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Energia", meta = (ClampMin = "0"))
	float EnergiaMax = 200.f;

	/** Energía por segundo que recupera sola (la red eléctrica la recarga). 0 = no se recarga. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Energia", meta = (ClampMin = "0"))
	float Regeneracion = 4.f;

	UPROPERTY(VisibleInstanceOnly, BlueprintReadOnly, Category = "Energia")
	float Energia = 0.f;
};
