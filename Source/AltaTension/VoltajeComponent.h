#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "VoltajeComponent.generated.h"

class UNiagaraSystem;
class UNiagaraComponent;
class AFuenteEnergia;

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnEnergiaCambio, float, Energia, float, EnergiaMax);
DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(FOnDrenadoCambio, bool, bDrenando, AFuenteEnergia*, Fuente);

/**
 * Sistema de poderes del protagonista: una barra de energía que se gasta con
 * los ataques y se rellena absorbiendo de fuentes de la ciudad.
 * Bajo la lluvia los poderes cuestan menos (mecánica propia del juego:
 * los aguaceros de la tarde en San José).
 */
UCLASS(ClassGroup = (AltaTension), meta = (BlueprintSpawnableComponent))
class ALTATENSION_API UVoltajeComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	UVoltajeComponent();

	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

	/** Rayo rápido desde Desde hacia Objetivo. Devuelve false si no hubo energía o está en enfriamiento. */
	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	bool DispararRayo(const FVector& Desde, const FVector& Objetivo);

	/** Onda de choque alrededor del jugador: empuja objetos y enemigos. */
	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	bool OndaExpansiva();

	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	void EmpezarDrenar();

	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	void DetenerDrenar();

	/** Gasta energía si hay suficiente. Útil para poderes hechos en Blueprint. */
	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	bool ConsumirEnergia(float Cantidad);

	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	void AgregarEnergia(float Cantidad);

	UFUNCTION(BlueprintPure, Category = "Voltaje")
	float GetEnergia() const { return Energia; }

	UFUNCTION(BlueprintPure, Category = "Voltaje")
	float GetPorcentaje() const { return EnergiaMax > 0.f ? Energia / EnergiaMax : 0.f; }

	UFUNCTION(BlueprintPure, Category = "Voltaje")
	bool EstaDrenando() const { return bDrenando; }

	/** Lo activa el sistema de clima. */
	UFUNCTION(BlueprintCallable, Category = "Voltaje")
	void SetLloviendo(bool bNuevo) { bLloviendo = bNuevo; }

	UPROPERTY(BlueprintAssignable, Category = "Voltaje")
	FOnEnergiaCambio OnEnergiaCambio;

	UPROPERTY(BlueprintAssignable, Category = "Voltaje")
	FOnDrenadoCambio OnDrenadoCambio;

	// ---------- Ajustes (todo editable desde el Blueprint) ----------

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Energia")
	float EnergiaMax = 100.f;

	/** Multiplicador de costo cuando llueve (0.6 = 40 % más barato). */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Energia")
	float FactorCostoLluvia = 0.6f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Rayo")
	float CostoRayo = 3.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Rayo")
	float DanoRayo = 20.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Rayo")
	float AlcanceRayo = 6000.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Rayo")
	float ImpulsoRayo = 30000.f;

	/** Segundos mínimos entre rayos. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Rayo")
	float CadenciaRayo = 0.15f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Onda")
	float CostoOnda = 25.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Onda")
	float DanoOnda = 35.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Onda")
	float RadioOnda = 700.f;

	/** Cambio de velocidad (cm/s) que reciben los objetos físicos dentro del radio. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Onda")
	float FuerzaOnda = 1500.f;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Drenar")
	float RadioDrenado = 400.f;

	/** Energía por segundo al absorber. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Drenar")
	float VelocidadDrenado = 45.f;

	// ---------- Efectos (crea los sistemas Niagara y asígnalos aquí) ----------

	/** Sistema tipo "beam". Debe tener un parámetro de usuario Vector llamado FinRayo. */
	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Efectos")
	TObjectPtr<UNiagaraSystem> EfectoRayo;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Efectos")
	TObjectPtr<UNiagaraSystem> EfectoImpacto;

	UPROPERTY(EditAnywhere, BlueprintReadWrite, Category = "Voltaje|Efectos")
	TObjectPtr<UNiagaraSystem> EfectoOnda;

protected:
	virtual void BeginPlay() override;

private:
	float Energia = 0.f;
	bool bDrenando = false;
	bool bLloviendo = false;
	float TiempoUltimoRayo = -1000.f;

	TWeakObjectPtr<AFuenteEnergia> FuenteActual;

	float CostoReal(float Base) const { return bLloviendo ? Base * FactorCostoLluvia : Base; }
	AController* GetControladorDueno() const;
	AFuenteEnergia* BuscarFuenteCercana() const;
	void NotificarEnergia();
};
